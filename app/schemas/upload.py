from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class ExcelUploadResponse(BaseModel):
    id: int
    file_name: str
    file_path: str
    status: str
    total_rows: int
    inserted_rows: int
    skipped_rows: int
    failed_rows: int
    error_message: str | None
    created_at: datetime | None
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class UploadStatusResponse(BaseModel):
    id: int
    file_name: str
    status: str
    error_message: str | None


class RowValidationError(BaseModel):
    row_number: int
    errors: list[str]


class ValidatedTaskRow(BaseModel):
    project_name: str
    task_name: str
    assigned_to: str
    start_date: date
    days_required: int
    end_date: date
    progress: float


class UploadProcessingResponse(BaseModel):
    upload_id: int
    status: str
    total_rows: int
    valid_rows: int
    inserted_rows: int
    skipped_rows: int
    failed_rows: int
    validated_rows: list[ValidatedTaskRow]
    row_errors: list[RowValidationError]


class ProjectTaskResponse(BaseModel):
    id: int
    project_name: str
    task_name: str
    assigned_to: str
    start_date: date
    days_required: int
    end_date: date
    progress: float

    model_config = ConfigDict(from_attributes=True)


class UploadDetailsResponse(BaseModel):
    upload: ExcelUploadResponse
    tasks: list[ProjectTaskResponse]