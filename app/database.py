"""
app/database.py

Tortoise ORM initialisation and the TORTOISE_ORM config dict.

Two things live here:
  1. TORTOISE_ORM  — read by aerich (migrations) and by init_db() at startup.
  2. init_db()     — called once from app/main.py lifespan to connect Tortoise.
"""

from tortoise import Tortoise

from app.config import get_settings

settings = get_settings()

# ── Tortoise ORM config ───────────────────────────────────────────────────────
# aerich reads this exact dict via aerich.ini → tortoise_orm = app.database.TORTOISE_ORM
TORTOISE_ORM: dict = {
    "connections": {
        # asyncpg driver — matches postgres:// URL scheme
        "default": settings.DATABASE_URL,
    },
    "apps": {
        "models": {
            # Register every model module here so Tortoise can discover them.
            # aerich also needs its own model for migration tracking.
            "models": [
                "app.models.user",
                "app.models.project",
                "app.models.issue",
                "app.models.activity",
                "aerich.models",          # aerich migration history table
            ],
            "default_connection": "default",
        }
    },
}


async def init_db() -> None:
    """
    Connect Tortoise ORM to PostgreSQL.
    Called inside the FastAPI lifespan context manager on startup.
    """
    await Tortoise.init(config=TORTOISE_ORM)


async def close_db() -> None:
    """
    Gracefully close all Tortoise connections.
    Called inside the FastAPI lifespan context manager on shutdown.
    """
    await Tortoise.close_connections()
