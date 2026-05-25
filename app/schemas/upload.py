from datetime import datetime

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