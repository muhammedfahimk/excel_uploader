from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Excel Upload API"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    upload_dir: str = "uploads"
    log_dir: str = "logs"

    mssql_driver: str = "ODBC Driver 18 for SQL Server"
    mssql_host: str = r"localhost\MSSQLSERVER01"
    mssql_port: int = 1433
    mssql_database: str = "excel_uploader"
    mssql_username: str = ""
    mssql_password: str = ""
    mssql_trust_server_certificate: str = "yes"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def base_dir(self) -> Path:
        return Path.cwd()

    @property
    def upload_path(self) -> Path:
        return self.base_dir / self.upload_dir

    @property
    def log_path(self) -> Path:
        return self.base_dir / self.log_dir


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.log_path.mkdir(parents=True, exist_ok=True)
    return settings