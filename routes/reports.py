from fastapi import APIRouter, HTTPException, status, Depends, Query, Request
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from tortoise.functions import Sum, Avg, Count
from tortoise.exceptions import DoesNotExist
from models import Product, Inventory, InventoryLog
from utils.auth import get_current_active_user, admin_required
import csv
import io

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/api/reports/inventory-summary", response_class=JSONResponse)
async def inventory_summary(
    current_user: models.User = Depends(get_current_active_user)
):
    """Get inventory summary by category"""
    summary = await Inventory.filter().prefetch_related("product").annotate(
        total_value=Sum(Inventory.quantity * Product.price),
        avg_price=Avg(Product.price),
        total_items=Sum(Inventory.quantity),
        product_count=Count(Product.id, distinct=True)
    ).group_by(Product.category)
    
    result = []
    for item in summary:
        result.append({
            "category": item.product.category,
            "total_value": float(item.total_value) if item.total_value else 0,
            "avg_price": float(item.avg_price) if item.avg_price else 0,
            "total_items": item.total_items or 0,
            "product_count": item.product_count or 0
        })
    
    return JSONResponse(content=result)

@router.get("/api/reports/export/csv", response_class=StreamingResponse)
async def export_inventory_csv(
    current_user: models.User = Depends(get_current_active_user)
):
    """Export inventory data to CSV"""
    inventory = await Inventory.filter().prefetch_related("product")
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(["Product ID", "Product Name", "Category", "Price", "Quantity", "Threshold", "Last Updated"])
    
    # Write rows
    for item in inventory:
        writer.writerow([
            item.product.id,
            item.product.name,
            item.product.category,
            str(item.product.price),
            str(item.quantity),
            str(item.threshold),
            item.last_updated.strftime("%Y-%m-%d %H:%M:%S")
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=inventory.csv"}
    )

@router.get("/api/reports/export/json", response_class=StreamingResponse)
async def export_inventory_json(
    current_user: models.User = Depends(get_current_active_user)
):
    """Export inventory data to JSON"""
    inventory = await Inventory.filter().prefetch_related("product")
    
    # Create JSON content
    import json
    data = []
    for item in inventory:
        data.append({
            "product_id": item.product.id,
            "product_name": item.product.name,
            "category": item.product.category,
            "price": float(item.product.price),
            "quantity": item.quantity,
            "threshold": item.threshold,
            "last_updated": item.last_updated.strftime("%Y-%m-%d %H:%M:%S")
        })
    
    output = io.StringIO()
    json.dump(data, output, indent=2)
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=inventory.json"}
    )

@router.get("/api/reports/low-stock", response_class=JSONResponse)
async def low_stock_report(
    current_user: models.User = Depends(get_current_active_user)
):
    """Get low stock report"""
    low_stock = await Inventory.filter(quantity__lt=Inventory.threshold).prefetch_related("product")
    
    result = []
    for item in low_stock:
        result.append({
            "product_id": item.product.id,
            "product_name": item.product.name,
            "category": item.product.category,
            "current_quantity": item.quantity,
            "threshold": item.threshold,
            "deficit": item.threshold - item.quantity
        })
    
    return JSONResponse(content=result)

# Web UI Routes
@router.get("/reports", response_class=HTMLResponse)
async def reports_page(
    request: Request,
    current_user: models.User = Depends(get_current_active_user)
):
    """Reports page"""
    # Get inventory summary
    summary = await Inventory.filter().prefetch_related("product").annotate(
        total_value=Sum(Inventory.quantity * Product.price),
        avg_price=Avg(Product.price),
        total_items=Sum(Inventory.quantity),
        product_count=Count(Product.id, distinct=True)
    ).group_by(Product.category)
    
    summary_data = []
    for item in summary:
        summary_data.append({
            "category": item.product.category,
            "total_value": float(item.total_value) if item.total_value else 0,
            "avg_price": float(item.avg_price) if item.avg_price else 0,
            "total_items": item.total_items or 0,
            "product_count": item.product_count or 0
        })
    
    # Get low stock items
    low_stock = await Inventory.filter(quantity__lt=Inventory.threshold).prefetch_related("product")
    
    return templates.TemplateResponse(
        "reports.html",
        {
            "request": request,
            "summary": summary_data,
            "low_stock": low_stock
        }
    )
