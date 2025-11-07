from models import User, Product, Inventory
from utils.auth import get_password_hash

async def seed_data():
    # Check if admin user exists
    admin_user = await User.filter(username="admin").first()
    if not admin_user:
        # Create admin user
        admin = await User.create(
            username="admin",
            email="admin@example.com",
            password_hash=get_password_hash("admin123"),
            role="admin"
        )
        print(f"Created admin user: {admin}")
    else:
        print("Admin user already exists")

    # Check if test user exists
    test_user = await User.filter(username="warehouser").first()
    if not test_user:
        # Create test warehouser
        warehouser = await User.create(
            username="warehouser",
            email="warehouser@example.com",
            password_hash=get_password_hash("warehouse123"),
            role="warehouser"
        )
        print(f"Created warehouser user: {warehouser}")
    else:
        print("Warehouser user already exists")

    # Check if products exist
    product_count = await Product.all().count()
    if product_count == 0:
        # Create sample products
        products = [
            {"name": "Laptop", "category": "Electronics", "price": 999.99, "description": "Dell XPS 13"},
            {"name": "Smartphone", "category": "Electronics", "price": 699.99, "description": "iPhone 14"},
            {"name": "Headphones", "category": "Electronics", "price": 199.99, "description": "Sony WH-1000XM5"},
            {"name": "T-shirt", "category": "Clothing", "price": 19.99, "description": "Cotton T-shirt"},
            {"name": "Jeans", "category": "Clothing", "price": 49.99, "description": "Denim jeans"},
            {"name": "Shoes", "category": "Clothing", "price": 79.99, "description": "Running shoes"},
            {"name": "Coffee Maker", "category": "Home Appliances", "price": 89.99, "description": "Nespresso machine"},
            {"name": "Refrigerator", "category": "Home Appliances", "price": 599.99, "description": "Samsung fridge"},
            {"name": "Book", "category": "Books", "price": 29.99, "description": "Python Programming"},
            {"name": "Notebook", "category": "Stationery", "price": 4.99, "description": "A5 notebook"}
        ]
        
        for product_data in products:
            product = await Product.create(**product_data)
            # Create inventory for each product
            await Inventory.create(
                product=product,
                quantity=50,
                threshold=10
            )
            print(f"Created product and inventory: {product.name}")
    else:
        print(f"Already have {product_count} products")
