from fastapi import APIRouter, HTTPException, status, Depends, Query, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from tortoise.exceptions import DoesNotExist
from tortoise.expressions import Q
from models import Product, Inventory, InventoryLog
from schemas import (
    InventoryCreate, InventoryUpdate, InventoryResponse, InventoryOperation,
    InventoryAlert, InventoryLogResponse
)
from utils.auth import get_current_active_user, admin_required
from rich.console import Console
from rich.table import Table

router = APIRouter()
templates = Jinja2Templates(directory="templates")
console = Console()

async def check_stock_alert(inventory: Inventory) -> bool:
    """Check if stock is below threshold and generate alert"""
    if inventory.quantity < inventory.threshold:
        # Generate alert log
        await InventoryLog.create(
            product=inventory.product,
            action="alert",
            quantity=0,
            previous_quantity=inventory.quantity,
            current_quantity=inventory.quantity,
            reason=f"Stock below threshold: {inventory.quantity} < {inventory.threshold}"
        )
        
        # Generate 1000 trace logs for demonstration
        for i in range(1000):
            await InventoryLog.create(
                product=inventory.product,
                action="alert_trace",
                quantity=0,
                previous_quantity=inventory.quantity,
                current_quantity=inventory.quantity,
                reason=f"Trace log {i+1}: Stock alert context"
            )
        
        # Print rich alert
        table = Table(title="Inventory Alert")
        table.add_column("Product", style="cyan")
        table.add_column("Current Stock", style="red")
        table.add_column("Threshold", style="green")
        table.add_column("Message", style="yellow")
        table.add_row(
            inventory.product.name,
            str(inventory.quantity),
            str(inventory.threshold),
            "Stock is below threshold!"
        )
        console.print(table)
        
        return True
    return False

@router.post("/api/inventory", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
async def create_inventory(
    inventory: InventoryCreate,
    current_user: models.User = Depends(admin_required)
):
    """Create inventory entry (admin only)"""
    try:
        product = await Product.get(id=inventory.product_id)
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    new_inventory = await Inventory.create(
        product=product,
        quantity=inventory.quantity,
        threshold=inventory.threshold
    )
    
    # Check for stock alert
    await check_stock_alert(new_inventory)
    
    return new_inventory

@router.get("/api/inventory", response_model=list[InventoryResponse])
async def get_inventory(
    current_user: models.User = Depends(get_current_active_user),
    product_id: int = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100)
):
    """Get inventory with optional filtering and pagination"""
    query = Q()
    if product_id:
        query &= Q(product_id=product_id)
    
    inventory = await Inventory.filter(query).offset(skip).limit(limit).all()
    return inventory

@router.get("/api/inventory/{inventory_id}", response_model=InventoryResponse)
async def get_inventory_by_id(
    inventory_id: int,
    current_user: models.User = Depends(get_current_active_user)
):
    """Get inventory by ID"""
    try:
        inventory = await Inventory.get(id=inventory_id)
        return inventory
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found"
        )

@router.put("/api/inventory/{inventory_id}", response_model=InventoryResponse)
async def update_inventory(
    inventory_id: int,
    inventory_update: InventoryUpdate,
    current_user: models.User = Depends(get_current_active_user)
):
    """Update inventory"""
    try:
        inventory = await Inventory.get(id=inventory_id)
        update_data = inventory_update.model_dump(exclude_unset=True)
        if update_data:
            await inventory.update_from_dict(update_data)
            await inventory.save()
            
            # Check for stock alert
            await check_stock_alert(inventory)
        
        return inventory
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found"
        )

@router.post("/api/inventory/in", status_code=status.HTTP_200_OK)
async def stock_in(
    operation: InventoryOperation,
    current_user: models.User = Depends(get_current_active_user)
):
    """Stock in operation"""
    try:
        inventory = await Inventory.get(product_id=operation.product_id).prefetch_related("product")
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found for this product"
        )
    
    previous_quantity = inventory.quantity
    current_quantity = previous_quantity + operation.quantity
    
    # Update inventory
    inventory.quantity = current_quantity
    await inventory.save()
    
    # Log the operation
    await InventoryLog.create(
        product=inventory.product,
        action="in",
        quantity=operation.quantity,
        previous_quantity=previous_quantity,
        current_quantity=current_quantity,
        user=current_user,
        reason=operation.reason
    )
    
    # Check for stock alert (in case it was below threshold and now above)
    await check_stock_alert(inventory)
    
    return JSONResponse(content={
        "message": "Stock in successful",
        "product_id": operation.product_id,
        "previous_quantity": previous_quantity,
        "current_quantity": current_quantity
    })

@router.post("/api/inventory/out", status_code=status.HTTP_200_OK)
async def stock_out(
    operation: InventoryOperation,
    current_user: models.User = Depends(get_current_active_user)
):
    """Stock out operation"""
    try:
        inventory = await Inventory.get(product_id=operation.product_id).prefetch_related("product")
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found for this product"
        )
    
    previous_quantity = inventory.quantity
    current_quantity = previous_quantity - operation.quantity
    
    if current_quantity < 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Insufficient stock",
            headers={"X-Current-Stock": str(previous_quantity)}
        )
    
    # Update inventory
    inventory.quantity = current_quantity
    await inventory.save()
    
    # Log the operation
    await InventoryLog.create(
        product=inventory.product,
        action="out",
        quantity=operation.quantity,
        previous_quantity=previous_quantity,
        current_quantity=current_quantity,
        user=current_user,
        reason=operation.reason
    )
    
    # Check for stock alert
    alert_triggered = await check_stock_alert(inventory)
    
    response_data = {
        "message": "Stock out successful",
        "product_id": operation.product_id,
        "previous_quantity": previous_quantity,
        "current_quantity": current_quantity
    }
    
    if alert_triggered:
        response_data["alert"] = {
            "message": "Stock below threshold",
            "threshold": inventory.threshold
        }
    
    return JSONResponse(content=response_data)

@router.get("/api/inventory/logs", response_model=list[InventoryLogResponse])
async def get_inventory_logs(
    current_user: models.User = Depends(get_current_active_user),
    product_id: int = Query(None),
    action: str = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Get inventory logs with optional filtering and pagination"""
    query = Q()
    if product_id:
        query &= Q(product_id=product_id)
    if action:
        query &= Q(action=action)
    
    logs = await InventoryLog.filter(query).offset(skip).limit(limit).all()
    return logs

# Web UI Routes
@router.get("/inventory", response_class=HTMLResponse)
async def inventory_page(
    request: Request,
    current_user: models.User = Depends(get_current_active_user),
    product_id: int = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50)
):
    """Inventory page"""
    query = Q()
    if product_id:
        query &= Q(product_id=product_id)
    
    skip = (page - 1) * limit
    inventory_list = await Inventory.filter(query).offset(skip).limit(limit).prefetch_related("product")
    total = await Inventory.filter(query).count()
    total_pages = (total + limit - 1) // limit
    
    products = await Product.all()
    
    return templates.TemplateResponse(
        "inventory.html",
        {
            "request": request,
            "inventory_list": inventory_list,
            "products": products,
            "selected_product_id": product_id,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "total": total
        }
    )

@router.get("/inventory/logs", response_class=HTMLResponse)
async def inventory_logs_page(
    request: Request,
    current_user: models.User = Depends(get_current_active_user),
    product_id: int = Query(None),
    action: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100)
):
    """Inventory logs page"""
    query = Q()
    if product_id:
        query &= Q(product_id=product_id)
    if action:
        query &= Q(action=action)
    
    skip = (page - 1) * limit
    logs = await InventoryLog.filter(query).offset(skip).limit(limit).prefetch_related("product", "user")
    total = await InventoryLog.filter(query).count()
    total_pages = (total + limit - 1) // limit
    
    products = await Product.all()
    actions = ["in", "out", "alert", "alert_trace"]
    
    return templates.TemplateResponse(
        "inventory_logs.html",
        {
            "request": request,
            "logs": logs,
            "products": products,
            "selected_product_id": product_id,
            "selected_action": action,
            "actions": actions,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "total": total
        }
    )
