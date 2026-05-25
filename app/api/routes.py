from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.upload import (
    ExcelUploadResponse,
    ProjectTaskResponse,
    UploadDetailsResponse,
    UploadProcessingResponse,
    UploadStatusResponse,
)
from app.services.excel_service import (
    get_upload_by_id,
    get_upload_with_tasks,
    list_uploads,
    process_uploaded_excel,
    upload_excel_file,
)

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/excel", response_model=ExcelUploadResponse, status_code=201)
def upload_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ExcelUploadResponse:
    return upload_excel_file(db, file)


@router.get("", response_model=list[ExcelUploadResponse])
def get_all_uploads(db: Session = Depends(get_db)) -> list[ExcelUploadResponse]:
    return list_uploads(db)


@router.get("/{upload_id}", response_model=UploadDetailsResponse)
def get_upload_details(upload_id: int, db: Session = Depends(get_db)) -> UploadDetailsResponse:
    upload = get_upload_with_tasks(db, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")

    return UploadDetailsResponse(
        upload=ExcelUploadResponse.model_validate(upload),
        tasks=[ProjectTaskResponse.model_validate(task) for task in upload.tasks],
    )


@router.get("/{upload_id}/status", response_model=UploadStatusResponse)
def get_upload_status(upload_id: int, db: Session = Depends(get_db)) -> UploadStatusResponse:
    upload = get_upload_by_id(db, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")

    return UploadStatusResponse(
        id=upload.id,
        file_name=upload.file_name,
        status=upload.status.value,
        error_message=upload.error_message,
    )


@router.post("/{upload_id}/process", response_model=UploadProcessingResponse)
def process_upload(upload_id: int, db: Session = Depends(get_db)) -> UploadProcessingResponse:
    upload = get_upload_by_id(db, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")

    result = process_uploaded_excel(db, upload)
    return UploadProcessingResponse(**result)