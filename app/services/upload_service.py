# File: app/services/upload_service.py
import shutil

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.logging_config import get_logger
from app.models import ExcelUpload, UploadStatus
from app.utils.excel_utils import build_unique_file_name, is_supported_excel_file


logger = get_logger(__name__)


def save_uploaded_file(file: UploadFile) -> str:
    settings = get_settings()

    if not file.filename:
        raise HTTPException(status_code=400, detail="File name is missing")

    if not is_supported_excel_file(file.filename):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Allowed: .xls, .xlsx",
        )

    stored_file_name = build_unique_file_name(file.filename)
    destination = settings.upload_path / stored_file_name

    try:
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info("Excel file saved to %s", destination)
    except OSError as exc:
        logger.exception("Failed to save uploaded Excel file")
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
    return create_upload_record(db=db, file_name=file.filename or "", file_path=file_path)


def list_uploads(db: Session) -> list[ExcelUpload]:
    return db.query(ExcelUpload).order_by(ExcelUpload.id.desc()).all()


def get_upload_by_id(db: Session, upload_id: int) -> ExcelUpload | None:
    return db.query(ExcelUpload).filter(ExcelUpload.id == upload_id).first()