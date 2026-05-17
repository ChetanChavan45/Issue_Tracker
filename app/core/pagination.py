"""
app/core/pagination.py — Reusable pagination utility.
"""

from typing import TypeVar, Callable, Awaitable
from pydantic import BaseModel
from tortoise.queryset import QuerySet

from app.schemas.common import PaginatedResponse

T = TypeVar("T", bound=BaseModel)
ModelType = TypeVar("ModelType")

async def paginate(
    queryset: QuerySet[ModelType],
    schema: Callable[[ModelType], T],
    page: int,
    page_size: int,
) -> PaginatedResponse[T]:
    """
    Executes a Tortoise ORM queryset with pagination and maps the results to a Pydantic schema.
    """
    total = await queryset.count()
    offset = (page - 1) * page_size
    items = await queryset.offset(offset).limit(page_size)

    return PaginatedResponse[T](
        data=[schema(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )
