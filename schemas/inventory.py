from pydantic import BaseModel, Field
from typing import Optional

class InventoryBase(BaseModel):
    product_id: int
    quantity: int = Field(..., ge=0)
    threshold: Optional[int] = Field(10, ge=0)

class InventoryCreate(InventoryBase):
    pass

class InventoryUpdate(BaseModel):
    quantity: Optional[int] = Field(None, ge=0)
    threshold: Optional[int] = Field(None, ge=0)

class InventoryResponse(InventoryBase):
    id: int
    last_updated: str

    class Config:
        from_attributes = True

class InventoryOperation(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)
    reason: Optional[str] = None

class InventoryAlert(BaseModel):
    product_id: int
    product_name: str
    current_quantity: int
    threshold: int
    message: str

class InventoryLogResponse(BaseModel):
    id: int
    product_id: int
    action: str
    quantity: int
    previous_quantity: int
    current_quantity: int
    user_id: Optional[int]
    reason: Optional[str]
    created_at: str

    class Config:
        from_attributes = True
