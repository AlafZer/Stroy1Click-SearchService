from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from enum import Enum

class MessageStatus(str, Enum):
    CREATED = "CREATED"
    SUCCEEDED = "SUCCEEDED"
    RETRYABLE = "RETRYABLE"
    FAILED = "FAILED"

class MessageType(str, Enum):
    CATEGORY_CREATED = "CATEGORY_CREATED"
    CATEGORY_UPDATED = "CATEGORY_UPDATED"
    CATEGORY_DELETED = "CATEGORY_DELETED"
    PRODUCT_CREATED = "PRODUCT_CREATED"
    PRODUCT_UPDATED = "PRODUCT_UPDATED"
    PRODUCT_DELETED = "PRODUCT_DELETED"

from pydantic import BaseModel

from pydantic import BaseModel
from typing import Any, Optional

class OutboxMessageDto(BaseModel):
    id: int
    type: str
    payload: Any
    createdAt: Any
    status: Optional[str] = None
    errorMessage: Optional[str] = None
    retryAttempts: int = 0

class ProductPayload(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    price: float
    inStock: bool
    categoryId: Optional[int] = None
    subcategoryId: Optional[int] = None
    productTypeId: Optional[int] = None

class CategoryPayload(BaseModel):
    id: int
    title: str
    image: Optional[str] = None