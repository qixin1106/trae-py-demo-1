from fastapi import APIRouter, HTTPException, status, Depends, Query, UploadFile, File, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from tortoise.exceptions import DoesNotExist
from tortoise.expressions import Q
from models import Product, Inventory
from schemas import ProductCreate, ProductUpdate, ProductResponse
from utils.auth import get_current_active_user, admin_required
import pandas as pd
import io

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.post("/api/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    product: ProductCreate,
    current_user: models.User = Depends(admin_required)
):
    """Create a new product (admin only)"""
    new_product = await Product.create(**product.model_dump())
    # Create inventory entry for the new product
    await Inventory.create(
        product=new_product,
        quantity=0,
        threshold=10
    )
    return new_product

@router.get("/api/products", response_model=list[ProductResponse])
async def get_products(
    current_user: models.User = Depends(get_current_active_user),
    category: str = Query(None),
    name: str = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100)
):
    """Get all products with optional filtering and pagination"""
    query = Q()
    if category:
        query &= Q(category__icontains=category)
    if name:
        query &= Q(name__icontains=name)
    
    products = await Product.filter(query).offset(skip).limit(limit).all()
    return products

@router.get("/api/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    current_user: models.User = Depends(get_current_active_user)
):
    """Get a product by ID"""
    try:
        product = await Product.get(id=product_id)
        return product
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

@router.put("/api/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_update: ProductUpdate,
    current_user: models.User = Depends(admin_required)
):
    """Update a product (admin only)"""
    try:
        product = await Product.get(id=product_id)
        update_data = product_update.model_dump(exclude_unset=True)
        if update_data:
            await product.update_from_dict(update_data)
            await product.save()
        return product
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

@router.delete("/api/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    current_user: models.User = Depends(admin_required)
):
    """Delete a product (admin only)"""
    try:
        product = await Product.get(id=product_id)
        await product.delete()
        return
    except DoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

@router.post("/api/products/bulk-import", status_code=status.HTTP_201_CREATED)
async def bulk_import_products(
    file: UploadFile = File(...),
    current_user: models.User = Depends(admin_required)
):
    """Bulk import products from CSV file (admin only)"""
    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV"
        )
    
    content = await file.read()
    df = pd.read_csv(io.StringIO(content.decode("utf-8")))
    
    # Validate CSV columns
    required_columns = ["name", "category", "price"]
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV must contain columns: {', '.join(required_columns)}"
        )
    
    # Process each row
    created_count = 0
    for _, row in df.iterrows():
        try:
            product_data = {
                "name": str(row["name"]),
                "category": str(row["category"]),
                "price": float(row["price"]),
                "description": str(row["description"]) if "description" in df.columns and pd.notna(row["description"]) else None
            }
            
            new_product = await Product.create(**product_data)
            await Inventory.create(
                product=new_product,
                quantity=int(row["quantity"]) if "quantity" in df.columns and pd.notna(row["quantity"]) else 0,
                threshold=int(row["threshold"]) if "threshold" in df.columns and pd.notna(row["threshold"]) else 10
            )
            created_count += 1
        except Exception as e:
            continue  # Skip invalid rows
    
    return JSONResponse(content={"message": f"Imported {created_count} products successfully"})

# Web UI Routes
@router.get("/products", response_class=HTMLResponse)
async def products_page(
    request: Request,
    current_user: models.User = Depends(get_current_active_user),
    category: str = Query(None),
    name: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50)
):
    """Products page"""
    query = Q()
    if category:
        query &= Q(category__icontains=category)
    if name:
        query &= Q(name__icontains=name)
    
    skip = (page - 1) * limit
    products = await Product.filter(query).offset(skip).limit(limit).all()
    total = await Product.filter(query).count()
    total_pages = (total + limit - 1) // limit
    
    return templates.TemplateResponse(
        "products.html",
        {
            "request": request,
            "products": products,
            "category": category,
            "name": name,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "total": total
        }
    )
