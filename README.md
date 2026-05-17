# Mini Issue Tracker API

A lightweight issue-tracking REST API built for the Backend Engineering Internship Assessment.

It provides functionality similar to a stripped-down Linear or Jira, allowing users to register, create projects, manage project memberships, and track issues through various states.

## Tech Stack
* **Language:** Python 3.11+
* **Framework:** FastAPI
* **Database:** PostgreSQL
* **ORM:** Tortoise ORM
* **Migrations:** Aerich
* **Package Manager:** `uv`
* **Authentication:** JWT Bearer (via `python-jose`)
* **Validation:** Pydantic v2

## Project Structure
This application follows a strict modular structure to enforce a clean separation of concerns:
* **`app/main.py`**: FastAPI app entrypoint, lifespan management, global exception handlers.
* **`app/routers/`**: HTTP transport layer. Thin handlers that validate request payloads and return standard HTTP responses.
* **`app/services/`**: Business logic layer. All complex data operations, permission checks, and activity logging happen here.
* **`app/models/`**: Database schema defined via Tortoise ORM models.
* **`app/schemas/`**: Pydantic v2 schemas for strict request/response validation and clean OpenAPI documentation.

## Setup Instructions

### 1. Prerequisites
- Python 3.11+
- PostgreSQL server running
- `uv` package manager installed (`pip install uv`)

### 2. Clone and Install
Clone the repository and install the dependencies using `uv`:
```bash
uv init --no-workspace
uv add fastapi "uvicorn[standard]" tortoise-orm aerich "python-jose[cryptography]" "passlib[bcrypt]" pydantic-settings python-multipart asyncpg
```
*(Dependencies are already defined in `pyproject.toml`, so running `uv sync` or letting `uv` manage the virtual environment automatically is recommended.)*

### 3. Environment Configuration
1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` to configure your PostgreSQL connection and provide a strong JWT secret key.
   ```env
   DATABASE_URL=postgres://postgres:yourpassword@localhost:5432/issue_tracker
   SECRET_KEY=generate_a_secure_random_string_here
   ```

### 4. Database Initialization
Ensure your PostgreSQL database (`issue_tracker`) exists. Then run the database migrations:
```bash
# Initialize the aerich migration configuration (if not already done)
aerich init -t app.database.TORTOISE_ORM

# Create the initial schema in the database
aerich init-db
```

### 5. Running the Application
Start the FastAPI development server:
```bash
uvicorn app.main:app --reload
```
The API will be available at `http://127.0.0.1:8000`.
Interactive API documentation (Swagger) is available at `http://127.0.0.1:8000/docs`.

---

## Example API Flow

Here is a typical workflow demonstrating how the API works. You can test this via the Swagger UI (`/docs`) or `curl`.

1. **Register a User:**
   `POST /auth/register`
   ```json
   {
     "email": "alice@example.com",
     "username": "alice",
     "password": "SecurePassword123"
   }
   ```

2. **Login to Obtain JWT:**
   `POST /auth/login`
   ```json
   {
     "email": "alice@example.com",
     "password": "SecurePassword123"
   }
   ```
   *Copy the `access_token` from the response.*

3. **Create a Project:**
   Include the JWT token in the `Authorization: Bearer <token>` header for this and all following requests.
   `POST /projects`
   ```json
   {
     "name": "Backend Refactor",
     "description": "Refactoring the legacy API"
   }
   ```
   *Note the `id` of the created project.*

4. **Create an Issue in the Project:**
   `POST /projects/{project_id}/issues`
   ```json
   {
     "title": "Migrate database schema",
     "description": "Move from SQLAlchemy to Tortoise ORM",
     "status": "TODO",
     "priority": "HIGH"
   }
   ```
   *Note the `id` of the created issue.*

5. **Update Issue (Triggers Activity Log):**
   `PATCH /projects/{project_id}/issues/{issue_id}`
   ```json
   {
     "status": "IN_PROGRESS"
   }
   ```

6. **View Activity Log:**
   `GET /projects/{project_id}/issues/{issue_id}/activity`
   You will see an append-only log detailing that the "status" field changed from "TODO" to "IN_PROGRESS".

## Key Design Decisions
- **Activity Logging**: The activity log is append-only and strictly tracks changes to specific fields (`status`, `priority`, `assignee_id`, `title`, `description`). It utilizes `model_fields_set` in Pydantic to ensure only modified fields are logged.
- **Authorization**: Granular role-based access control. Project owners have full control; members have read/write access to issues. Permission failures explicitly return `403 Forbidden` rather than generic 404s.
- **Soft Deletion**: Issues are marked as `is_deleted=True` rather than physically removed, preserving their associated activity audit logs.
- **Response Envelopes**: All list endpoints strictly follow a uniform paginated format `{"data": [...], "total": N, "page": N, "page_size": N}` using generic Pydantic models.
