from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from tortoise.exceptions import DoesNotExist
from contextlib import asynccontextmanager
import models
import schemas
from utils.database import init_db, close_db
from utils.seed import seed_data
from routes import auth, products, inventory, reports, dashboard

# Create lifespan event handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup event
    await init_db()
    await seed_data()  # Seed initial data
    yield
    # Shutdown event
    await close_db()

# Initialize FastAPI app
app = FastAPI(
    title="InventoryManager API",
    description="Inventory management system with FastAPI and Tortoise-ORM",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(inventory.router)
app.include_router(reports.router)
app.include_router(dashboard.router)

# Custom exception handlers
@app.exception_handler(DoesNotExist)
async def does_not_exist_handler(request: Request, exc: DoesNotExist):
    return JSONResponse(
        status_code=404,
        content={"detail": "Item not found"}
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# Root endpoint
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return dashboard.home(request)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
