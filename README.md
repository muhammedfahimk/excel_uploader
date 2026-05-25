````md
# Excel Upload API

Offline-ready FastAPI application for uploading Excel data into MSSQL with validation, duplicate prevention, status tracking, and database insertion.

## Features

- Upload Excel files (`.xls`, `.xlsx`)
- Read and validate Excel data
- Detect actual header row automatically
- Validate mandatory columns
- Validate row values and data types
- Skip empty rows
- Prevent duplicate row insertion
- Insert valid rows into MSSQL
- Track upload status:
  - Pending
  - Processing
  - Completed
  - Failed
- Store upload summary in database
- Works offline after required dependencies are installed locally

## Tech Stack

- FastAPI
- SQLAlchemy
- Alembic
- MSSQL
- pandas
- openpyxl
- pyodbc

## Project Structure

```text
excel_uploader/
├── alembic/
│   ├── versions/
│   ├── env.py
│   ├── README
│   └── script.py.mako
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── upload.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── excel_service.py
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── logging_config.py
│   ├── main.py
│   └── models.py
├── uploads/
├── logs/
├── requirements.txt
├── alembic.ini
├── .env
├── .gitignore
└── README.md
````

## Sample Excel Structure

The current implementation is based on a sample Excel file with these columns:

* `Project Name`
* `Task Name`
* `Assigned to`
* `Start Date`
* `Days Required`
* `End Date`
* `Progress`

The uploaded file may contain title rows before the actual header row. The application automatically detects the real header row.

## Database Tables

### 1. `excel_uploads`

Stores upload file information and processing summary.

Columns include:

* `id`
* `file_name`
* `file_path`
* `status`
* `total_rows`
* `inserted_rows`
* `skipped_rows`
* `failed_rows`
* `error_message`
* `created_at`
* `updated_at`

### 2. `project_tasks`

Stores valid inserted Excel rows.

Columns include:

* `id`
* `upload_id`
* `project_name`
* `task_name`
* `assigned_to`
* `start_date`
* `days_required`
* `end_date`
* `progress`
* `created_at`

## Validation Rules

### Mandatory columns

The uploaded Excel file must contain:

* `Project Name`
* `Task Name`
* `Assigned to`
* `Start Date`
* `Days Required`
* `End Date`
* `Progress`

### Row validation

Each non-empty row is validated for:

* `Project Name` must not be empty
* `Task Name` must not be empty
* `Assigned to` must not be empty
* `Start Date` must be a valid date
* `Days Required` must be a valid integer
* `End Date` must be a valid date
* `Progress` must be a valid number

### Empty row handling

* fully empty rows are skipped

### Duplicate row handling

* duplicate rows inside the same uploaded file are skipped
* rows already existing in the database are skipped

Duplicate comparison is currently based on:

* `project_name`
* `task_name`
* `assigned_to`
* `start_date`

## Prerequisites

Install these before running the application:

* Python 3.11+
* Microsoft SQL Server
* SQL Server Management Studio
* ODBC Driver for SQL Server

## Database Setup

1. Install Microsoft SQL Server
2. Open SQL Server Management Studio
3. Connect to your local SQL Server instance
4. Create the database:

```sql
CREATE DATABASE excel_uploader;
```

## Virtual Environment Setup

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the project root.

Example:

```env
APP_NAME=Excel Upload API
APP_ENV=development
APP_HOST=0.0.0.0
APP_PORT=8000
LOG_LEVEL=INFO

UPLOAD_DIR=uploads
LOG_DIR=logs

MSSQL_DRIVER=ODBC Driver 18 for SQL Server
MSSQL_HOST=localhost\MSSQLSERVER01
MSSQL_PORT=1433
MSSQL_DATABASE=excel_uploader
MSSQL_USERNAME=
MSSQL_PASSWORD=
MSSQL_TRUST_SERVER_CERTIFICATE=yes
```

## Alembic Setup

Alembic is used for database migrations.

### Initialize Alembic

```bash
alembic init alembic
```

### Create migration

```bash
alembic revision --autogenerate -m "create excel uploads and project tasks tables"
```

### Run migration

```bash
alembic upgrade head
```

## Run the Application

```bash
uvicorn app.main:app --reload
```

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

Health API:

```text
http://127.0.0.1:8000/health
```

## API Endpoints

### 1. Upload Excel file

**POST** `/uploads/excel`

Uploads an Excel file and creates an upload record with status `Pending`.

### 2. List all uploads

**GET** `/uploads`

Returns all uploaded file records.

### 3. Get upload status

**GET** `/uploads/{upload_id}/status`

Returns current upload status and error message if any.

### 4. Process uploaded Excel

**POST** `/uploads/{upload_id}/process`

This will:

* detect the actual header row
* validate required columns
* validate each row
* skip empty rows
* prevent duplicate row insertion
* insert valid rows into MSSQL
* update upload summary counts
* update upload status

### 5. Get upload details

**GET** `/uploads/{upload_id}`

Returns:

* upload file summary
* inserted task rows for that upload

## Upload Processing Flow

1. Upload Excel file
2. Save file locally in `uploads/`
3. Create DB record in `excel_uploads` with `Pending`
4. Process file using `/uploads/{id}/process`
5. Change status to `Processing`
6. Read Excel and detect header row
7. Validate mandatory columns
8. Validate each row
9. Skip empty rows
10. Skip duplicate rows
11. Insert valid rows into `project_tasks`
12. Update counts:

    * total rows
    * inserted rows
    * skipped rows
    * failed rows
13. Change status to `Completed`
14. If processing fails, change status to `Failed`

## Offline Support

The application works offline after the following are installed locally:

* Python dependencies
* SQL Server
* ODBC Driver

No internet connection is required during upload processing.

## Logging

Application logs are written to:

```text
logs/application.log
```

## Current Scope

Implemented:

* Excel upload API
* MSSQL integration
* Alembic migrations
* upload status tracking
* automatic header row detection
* mandatory column validation
* row-level validation
* empty row handling
* duplicate handling
* database insertion
* upload details API
* logging
* error handling

## Notes

* Uploading the same file twice is allowed
* Duplicate data rows are prevented from being inserted again
* File-level duplicate detection is not implemented
* Current implementation is based on the provided sample Excel structure


```
```
