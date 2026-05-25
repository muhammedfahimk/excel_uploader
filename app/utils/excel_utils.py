from pathlib import Path
from uuid import uuid4


SUPPORTED_EXCEL_EXTENSIONS = {".xls", ".xlsx"}


def is_supported_excel_file(file_name: str) -> bool:
    return Path(file_name).suffix.lower() in SUPPORTED_EXCEL_EXTENSIONS


def build_unique_file_name(file_name: str) -> str:
    file_path = Path(file_name)
    unique_suffix = uuid4().hex
    return f"{file_path.stem}_{unique_suffix}{file_path.suffix.lower()}"