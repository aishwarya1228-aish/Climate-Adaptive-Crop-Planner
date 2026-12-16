"""Shared schema helpers."""
from pydantic import BaseModel


class Paginated(BaseModel):
    total: int
    page: int
    page_size: int
    items: list
