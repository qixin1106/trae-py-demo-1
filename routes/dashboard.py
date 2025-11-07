from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from models import User, Product, Inventory, InventoryLog
from utils.auth import get_current_active_user

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    current_user: User = Depends(get_current_active_user)
):
    """Dashboard page"""
    # Get statistics based on user role
    if current_user.role == "admin":
        # Admin dashboard statistics
        total_users = await User.all().count()
        total_products = await Product.all().count()
        total_inventory = await Inventory.all().count()
        total_logs = await InventoryLog.all().count()
        
        # Get recent logs
        recent_logs = await InventoryLog.filter().order_by("-created_at").limit(10).prefetch_related("product", "user")
        
        # Get low stock items
        low_stock = await Inventory.filter(quantity__lt=Inventory.threshold).prefetch_related("product").limit(10)
        
        return templates.TemplateResponse(
            "dashboard_admin.html",
            {
                "request": request,
                "current_user": current_user,
                "total_users": total_users,
                "total_products": total_products,
                "total_inventory": total_inventory,
                "total_logs": total_logs,
                "recent_logs": recent_logs,
                "low_stock": low_stock
            }
        )
    else:
        # Warehouser dashboard statistics
        total_products = await Product.all().count()
        total_inventory = await Inventory.all().count()
        
        # Get recent logs by this user
        recent_logs = await InventoryLog.filter(user=current_user).order_by("-created_at").limit(10).prefetch_related("product")
        
        # Get low stock items
        low_stock = await Inventory.filter(quantity__lt=Inventory.threshold).prefetch_related("product").limit(10)
        
        return templates.TemplateResponse(
            "dashboard_warehouser.html",
            {
                "request": request,
                "current_user": current_user,
                "total_products": total_products,
                "total_inventory": total_inventory,
                "recent_logs": recent_logs,
                "low_stock": low_stock
            }
        )

@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page - redirect to login or dashboard"""
    # Check if user is logged in via cookie
    access_token = request.cookies.get("access_token")
    if access_token:
        return RedirectResponse(url="/dashboard", status_code=303)
    return RedirectResponse(url="/login", status_code=303)
