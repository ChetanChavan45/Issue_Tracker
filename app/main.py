"""
app/main.py — FastAPI Application Setup

Bootstraps the application, configures the database lifecycle,
and registers all routers.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from tortoise.exceptions import DoesNotExist

from app.config import get_settings
from app.database import close_db, init_db
from app.routers import auth, issues, projects, users

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle.
    Initialize Tortoise ORM on startup, close on shutdown.
    """
    if not settings.DATABASE_URL or settings.DATABASE_URL == "postgres://postgres:yourpassword@localhost:5432/issue_tracker":
        raise RuntimeError("DATABASE_URL is not set or still using the default placeholder in .env")
    if not settings.SECRET_KEY or settings.SECRET_KEY == "your-very-secret-key-change-this-in-production":
        raise RuntimeError("SECRET_KEY is not set securely. Please update your .env file.")

    await init_db()
    yield
    await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Mini Issue Tracker API — Backend Intern Assessment",
    lifespan=lifespan,
    # Configure Swagger UI documentation
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Exception Handlers ────────────────────────────────────────────────────────

@app.exception_handler(DoesNotExist)
async def tortoise_does_not_exist_handler(request: Request, exc: DoesNotExist):
    """
    Catch unhandled Tortoise ORM DoesNotExist exceptions globally and
    return a clean 404 instead of a 500 server error.
    """
    return JSONResponse(
        status_code=404,
        content={"detail": "Resource not found"},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Format Pydantic validation errors nicely.
    """
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()},
    )


# ── Register Routers ──────────────────────────────────────────────────────────

# Auth and Users routes
app.include_router(auth.router)
app.include_router(users.router)

# Projects and Issues routes
# Issues router relies on {project_id} from the path prefix defined in its module
app.include_router(projects.router)
app.include_router(issues.router)


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {"message": f"Welcome to {settings.APP_NAME}", "version": settings.APP_VERSION}
