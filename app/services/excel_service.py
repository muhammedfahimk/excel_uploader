from datetime import date, datetime
from pathlib import Path
from uuid import uuid4
import shutil

import pandas as pd
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.logging_config import get_logger
from app.models import ExcelUpload, ProjectTask, UploadStatus

logger = get_logger(__name__)

SUPPORTED_EXTENSIONS = {".xls", ".xlsx"}
REQUIRED_COLUMNS = [
    "Project Name",
    "Task Name",
    "Assigned to",
    "Start Date",
    "Days Required",
    "End Date",
    "Progress",
]


def _is_supported_excel_file(file_name: str) -> bool:
    return Path(file_name).suffix.lower() in SUPPORTED_EXTENSIONS


def _build_unique_file_name(file_name: str) -> str:
    file_path = Path(file_name)
    return f"{file_path.stem}_{uuid4().hex}{file_path.suffix.lower()}"


def _normalize_text(value: object) -> str:
    return " ".join(str(value).strip().split())


def _normalize_column_name(value: object) -> str:
    return _normalize_text(value)


def _is_empty_value(value: object) -> bool:
    if pd.isna(value):
        return True
    if isinstance(value, str) and not value.strip():
        return True
    return False


def _is_empty_row(row: pd.Series) -> bool:
    return all(_is_empty_value(value) for value in row.tolist())


def _parse_date(value: object) -> date | None:
    if _is_empty_value(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def _parse_int(value: object) -> int | None:
    if _is_empty_value(value):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _parse_float(value: object) -> float | None:
    if _is_empty_value(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _detect_header_row(file_path: str) -> int:
    dataframe = pd.read_excel(file_path, header=None)
    expected = {column.lower() for column in REQUIRED_COLUMNS}

    for index, row in dataframe.iterrows():
        row_values = {
            _normalize_column_name(cell).lower()
            for cell in row.tolist()
            if str(cell).strip() and str(cell).strip().lower() != "nan"
        }
        if expected.issubset(row_values):
            return int(index)

    raise ValueError("Could not detect the Excel header row")


def _read_excel(file_path: str) -> pd.DataFrame:
    header_row = _detect_header_row(file_path)
    dataframe = pd.read_excel(file_path, header=header_row)
    dataframe.columns = [_normalize_column_name(column) for column in dataframe.columns]
    return dataframe


def _validate_columns(dataframe: pd.DataFrame) -> list[str]:
    return [column for column in REQUIRED_COLUMNS if column not in dataframe.columns]


def _validate_row(row: pd.Series) -> tuple[dict | None, list[str], bool]:
    if _is_empty_row(row):
        return None, [], True

    errors: list[str] = []

    project_name = _normalize_text(row.get("Project Name", ""))
    task_name = _normalize_text(row.get("Task Name", ""))
    assigned_to = _normalize_text(row.get("Assigned to", ""))

    start_date = _parse_date(row.get("Start Date"))
    days_required = _parse_int(row.get("Days Required"))
    end_date = _parse_date(row.get("End Date"))
    progress = _parse_float(row.get("Progress"))

    if not project_name:
        errors.append("Project Name is required")
    if not task_name:
        errors.append("Task Name is required")
    if not assigned_to:
        errors.append("Assigned to is required")
    if not start_date:
        errors.append("Start Date must be valid")
    if days_required is None:
        errors.append("Days Required must be valid")
    if not end_date:
        errors.append("End Date must be valid")
    if progress is None:
        errors.append("Progress must be valid")

    if errors:
        return None, errors, False

    return (
        {
            "project_name": project_name,
            "task_name": task_name,
            "assigned_to": assigned_to,
            "start_date": start_date,
            "days_required": days_required,
            "end_date": end_date,
            "progress": progress,
        },
        [],
        False,
    )


def _build_duplicate_key(row_data: dict) -> tuple[str, str, str, date]:
    return (
        row_data["project_name"].lower(),
        row_data["task_name"].lower(),
        row_data["assigned_to"].lower(),
        row_data["start_date"],
    )


def _row_exists_in_db(db: Session, row_data: dict) -> bool:
    existing = (
        db.query(ProjectTask)
        .filter(
            ProjectTask.project_name == row_data["project_name"],
            ProjectTask.task_name == row_data["task_name"],
            ProjectTask.assigned_to == row_data["assigned_to"],
            ProjectTask.start_date == row_data["start_date"],
        )
        .first()
    )
    return existing is not None


def save_uploaded_file(file: UploadFile) -> str:
    settings = get_settings()

    if not file.filename:
        raise HTTPException(status_code=400, detail="File name is missing")

    if not _is_supported_excel_file(file.filename):
        raise HTTPException(status_code=400, detail="Only .xls and .xlsx files are allowed")

    stored_file_name = _build_unique_file_name(file.filename)
    destination = settings.upload_path / stored_file_name

    try:
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info("Excel file saved to %s", destination)
    except OSError as exc:
        logger.exception("Failed to save uploaded file")
        raise HTTPException(status_code=500, detail="Failed to save uploaded file") from exc
    finally:
        file.file.close()

    return str(destination)


def create_upload_record(db: Session, file_name: str, file_path: str) -> ExcelUpload:
    upload = ExcelUpload(
        file_name=file_name,
        file_path=file_path,
        status=UploadStatus.PENDING,
        total_rows=0,
        inserted_rows=0,
        skipped_rows=0,
        failed_rows=0,
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)
    logger.info("Upload record created with id=%s", upload.id)
    return upload


def upload_excel_file(db: Session, file: UploadFile) -> ExcelUpload:
    file_path = save_uploaded_file(file)
    return create_upload_record(db, file.filename or "", file_path)


def list_uploads(db: Session) -> list[ExcelUpload]:
    return db.query(ExcelUpload).order_by(ExcelUpload.id.desc()).all()


def get_upload_by_id(db: Session, upload_id: int) -> ExcelUpload | None:
    return db.query(ExcelUpload).filter(ExcelUpload.id == upload_id).first()


def get_upload_with_tasks(db: Session, upload_id: int) -> ExcelUpload | None:
    return (
        db.query(ExcelUpload)
        .options(joinedload(ExcelUpload.tasks))
        .filter(ExcelUpload.id == upload_id)
        .first()
    )


def update_upload_status(
    db: Session,
    upload: ExcelUpload,
    status: UploadStatus,
    total_rows: int | None = None,
    inserted_rows: int | None = None,
    skipped_rows: int | None = None,
    failed_rows: int | None = None,
    error_message: str | None = None,
) -> ExcelUpload:
    upload.status = status
    upload.error_message = error_message

    if total_rows is not None:
        upload.total_rows = total_rows
    if inserted_rows is not None:
        upload.inserted_rows = inserted_rows
    if skipped_rows is not None:
        upload.skipped_rows = skipped_rows
    if failed_rows is not None:
        upload.failed_rows = failed_rows

    db.add(upload)
    db.commit()
    db.refresh(upload)
    logger.info("Upload id=%s status updated to %s", upload.id, upload.status.value)
    return upload


def process_uploaded_excel(db: Session, upload: ExcelUpload) -> dict:
    update_upload_status(db, upload, UploadStatus.PROCESSING)

    try:
        dataframe = _read_excel(upload.file_path)
        missing_columns = _validate_columns(dataframe)

        if missing_columns:
            message = ", ".join(f"Missing column: {column}" for column in missing_columns)
            update_upload_status(db, upload, UploadStatus.FAILED, error_message=message)
            return {
                "upload_id": upload.id,
                "status": UploadStatus.FAILED.value,
                "total_rows": 0,
                "valid_rows": 0,
                "inserted_rows": 0,
                "skipped_rows": 0,
                "failed_rows": 0,
                "validated_rows": [],
                "row_errors": [],
            }

        validated_rows: list[dict] = []
        row_errors: list[dict] = []
        skipped_rows = 0
        seen_keys: set[tuple[str, str, str, date]] = set()

        for excel_row_number, (_, row) in enumerate(dataframe.iterrows(), start=2):
            validated_row, errors, is_empty = _validate_row(row)

            if is_empty:
                skipped_rows += 1
                continue

            if errors:
                row_errors.append({"row_number": excel_row_number, "errors": errors})
                continue

            duplicate_key = _build_duplicate_key(validated_row)

            if duplicate_key in seen_keys:
                skipped_rows += 1
                continue

            seen_keys.add(duplicate_key)
            validated_rows.append(validated_row)

        inserted_rows = 0

        for row_data in validated_rows:
            if _row_exists_in_db(db, row_data):
                skipped_rows += 1
                continue

            task = ProjectTask(
                upload_id=upload.id,
                project_name=row_data["project_name"],
                task_name=row_data["task_name"],
                assigned_to=row_data["assigned_to"],
                start_date=row_data["start_date"],
                days_required=row_data["days_required"],
                end_date=row_data["end_date"],
                progress=row_data["progress"],
            )
            db.add(task)
            inserted_rows += 1

        db.commit()

        total_rows = len(dataframe.index)
        failed_rows = len(row_errors)

        update_upload_status(
            db,
            upload,
            UploadStatus.COMPLETED,
            total_rows=total_rows,
            inserted_rows=inserted_rows,
            skipped_rows=skipped_rows,
            failed_rows=failed_rows,
        )

        return {
            "upload_id": upload.id,
            "status": UploadStatus.COMPLETED.value,
            "total_rows": total_rows,
            "valid_rows": len(validated_rows),
            "inserted_rows": inserted_rows,
            "skipped_rows": skipped_rows,
            "failed_rows": failed_rows,
            "validated_rows": validated_rows,
            "row_errors": row_errors,
        }
    except Exception as exc:
        logger.exception("Processing failed for upload id=%s", upload.id)
        db.rollback()
        update_upload_status(db, upload, UploadStatus.FAILED, error_message=str(exc))
        raise