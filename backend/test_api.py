import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from httpx import AsyncClient, ASGITransport
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

TEST_DB_NAME = "test_sweet_shop"

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

@pytest.fixture(scope="function")
async def test_db():
    mongo_url = os.environ['MONGO_URL']
    client = AsyncIOMotorClient(mongo_url)
    db = client[TEST_DB_NAME]
    
    yield db
    
    # Cleanup: drop all collections
    await db.users.delete_many({})
    await db.sweets.delete_many({})
    client.close()

@pytest.fixture(scope="function")
async def client(test_db):
    # Override the database in dependencies.py
    from server import app
    import dependencies
    
    original_get_db = dependencies.get_db
    
    async def override_get_db():
        return test_db
    
    dependencies.get_db = override_get_db
    dependencies.db = test_db
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    # Restore original
    dependencies.get_db = original_get_db

@pytest.fixture
async def registered_user(client):
    user_data = {
        "name": "Test User",
        "email": "test@example.com",
        "password": "testpass123"
    }
    response = await client.post("/api/auth/register", json=user_data)
    return {**user_data, "id": response.json()["id"]}

@pytest.fixture
async def admin_user(client, test_db):
    from auth import get_password_hash
    import uuid
    
    admin_data = {
        "id": str(uuid.uuid4()),
        "name": "Admin User",
        "email": "admin@example.com",
        "hashed_password": get_password_hash("adminpass123"),
        "is_admin": True
    }
    
    await test_db.users.insert_one(admin_data)
    return {"email": "admin@example.com", "password": "adminpass123", "id": admin_data["id"]}

@pytest.fixture
async def auth_token(client, registered_user):
    response = await client.post(
        "/api/auth/login",
        params={"email": registered_user["email"], "password": registered_user["password"]}
    )
    return response.json()["access_token"]

@pytest.fixture
async def admin_token(client, admin_user):
    response = await client.post(
        "/api/auth/login",
        params={"email": admin_user["email"], "password": admin_user["password"]}
    )
    return response.json()["access_token"]

# ============ AUTH TESTS ============
@pytest.mark.anyio
async def test_register_user(client):
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "John Doe",
            "email": "john@example.com",
            "password": "securepass123"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "John Doe"
    assert data["email"] == "john@example.com"
    assert data["is_admin"] == False
    assert "id" in data

@pytest.mark.anyio
async def test_register_duplicate_email(client, registered_user):
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "Another User",
            "email": registered_user["email"],
            "password": "password123"
        }
    )
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"].lower()

@pytest.mark.anyio
async def test_login_success(client, registered_user):
    response = await client.post(
        "/api/auth/login",
        params={"email": registered_user["email"], "password": registered_user["password"]}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

@pytest.mark.anyio
async def test_login_wrong_password(client, registered_user):
    response = await client.post(
        "/api/auth/login",
        params={"email": registered_user["email"], "password": "wrongpassword"}
    )
    assert response.status_code == 401

@pytest.mark.anyio
async def test_login_nonexistent_user(client):
    response = await client.post(
        "/api/auth/login",
        params={"email": "nonexistent@example.com", "password": "password"}
    )
    assert response.status_code == 401

# ============ JWT PROTECTION TESTS ============
@pytest.mark.anyio
async def test_access_protected_route_without_token(client):
    response = await client.get("/api/sweets")
    assert response.status_code == 403

@pytest.mark.anyio
async def test_access_protected_route_with_token(client, auth_token):
    response = await client.get(
        "/api/sweets",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200

# ============ SWEET CRUD TESTS ============
@pytest.mark.anyio
async def test_create_sweet(client, auth_token):
    response = await client.post(
        "/api/sweets",
        json={
            "name": "Chocolate Bar",
            "category": "Chocolate",
            "price": 2.50,
            "quantity": 100
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Chocolate Bar"
    assert data["price"] == 2.50
    assert "id" in data

@pytest.mark.anyio
async def test_create_duplicate_sweet_name(client, auth_token):
    sweet_data = {
        "name": "Unique Sweet",
        "category": "Candy",
        "price": 1.50,
        "quantity": 50
    }
    
    await client.post("/api/sweets", json=sweet_data, headers={"Authorization": f"Bearer {auth_token}"})
    response = await client.post("/api/sweets", json=sweet_data, headers={"Authorization": f"Bearer {auth_token}"})
    
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"].lower()

@pytest.mark.anyio
async def test_get_all_sweets(client, auth_token):
    # Create some sweets
    sweets = [
        {"name": "Sweet1", "category": "Cat1", "price": 1.0, "quantity": 10},
        {"name": "Sweet2", "category": "Cat2", "price": 2.0, "quantity": 20},
    ]
    
    for sweet in sweets:
        await client.post("/api/sweets", json=sweet, headers={"Authorization": f"Bearer {auth_token}"})
    
    response = await client.get("/api/sweets", headers={"Authorization": f"Bearer {auth_token}"})
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2

@pytest.mark.anyio
async def test_update_sweet(client, auth_token):
    # Create sweet
    create_response = await client.post(
        "/api/sweets",
        json={"name": "OldSweet", "category": "Old", "price": 1.0, "quantity": 10},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    sweet_id = create_response.json()["id"]
    
    # Update sweet
    response = await client.put(
        f"/api/sweets/{sweet_id}",
        json={"name": "NewSweet", "price": 2.0},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "NewSweet"
    assert data["price"] == 2.0
    assert data["category"] == "Old"  # Unchanged

@pytest.mark.anyio
async def test_delete_sweet_admin_only(client, auth_token, admin_token):
    # Create sweet
    create_response = await client.post(
        "/api/sweets",
        json={"name": "ToDelete", "category": "Test", "price": 1.0, "quantity": 10},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    sweet_id = create_response.json()["id"]
    
    # Try to delete as regular user - should fail
    response = await client.delete(
        f"/api/sweets/{sweet_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 403
    
    # Delete as admin - should succeed
    response = await client.delete(
        f"/api/sweets/{sweet_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 204

# ============ SEARCH TESTS ============
@pytest.mark.anyio
async def test_search_by_name(client, auth_token):
    # Create test sweets
    await client.post(
        "/api/sweets",
        json={"name": "Milk Chocolate", "category": "Chocolate", "price": 3.0, "quantity": 50},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    await client.post(
        "/api/sweets",
        json={"name": "Dark Chocolate", "category": "Chocolate", "price": 3.5, "quantity": 40},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    response = await client.get(
        "/api/sweets/search?name=chocolate",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2
    assert all("chocolate" in sweet["name"].lower() for sweet in data)

@pytest.mark.anyio
async def test_search_by_category(client, auth_token):
    await client.post(
        "/api/sweets",
        json={"name": "Gummy Bear", "category": "Gummy", "price": 1.5, "quantity": 100},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    response = await client.get(
        "/api/sweets/search?category=gummy",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert all("gummy" in sweet["category"].lower() for sweet in data)

@pytest.mark.anyio
async def test_search_by_price_range(client, auth_token):
    await client.post(
        "/api/sweets",
        json={"name": "Cheap Candy", "category": "Candy", "price": 0.5, "quantity": 200},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    await client.post(
        "/api/sweets",
        json={"name": "Mid Candy", "category": "Candy", "price": 2.5, "quantity": 100},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    await client.post(
        "/api/sweets",
        json={"name": "Expensive Candy", "category": "Candy", "price": 5.0, "quantity": 50},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    response = await client.get(
        "/api/sweets/search?min_price=1.0&max_price=3.0",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert all(1.0 <= sweet["price"] <= 3.0 for sweet in data)

# ============ INVENTORY TESTS ============
@pytest.mark.anyio
async def test_purchase_sweet_success(client, auth_token):
    # Create sweet
    create_response = await client.post(
        "/api/sweets",
        json={"name": "Lollipop", "category": "Candy", "price": 1.0, "quantity": 20},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    sweet_id = create_response.json()["id"]
    
    # Purchase
    response = await client.post(
        f"/api/sweets/{sweet_id}/purchase",
        json={"quantity": 5},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["quantity"] == 15

@pytest.mark.anyio
async def test_purchase_insufficient_quantity(client, auth_token):
    # Create sweet with low quantity
    create_response = await client.post(
        "/api/sweets",
        json={"name": "Limited Candy", "category": "Candy", "price": 1.0, "quantity": 3},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    sweet_id = create_response.json()["id"]
    
    # Try to purchase more than available
    response = await client.post(
        f"/api/sweets/{sweet_id}/purchase",
        json={"quantity": 5},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 400
    assert "not enough" in response.json()["detail"].lower()

@pytest.mark.anyio
async def test_restock_admin_only(client, auth_token, admin_token):
    # Create sweet
    create_response = await client.post(
        "/api/sweets",
        json={"name": "Restockable", "category": "Candy", "price": 1.0, "quantity": 10},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    sweet_id = create_response.json()["id"]
    
    # Try to restock as regular user - should fail
    response = await client.post(
        f"/api/sweets/{sweet_id}/restock",
        json={"quantity": 50},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 403
    
    # Restock as admin - should succeed
    response = await client.post(
        f"/api/sweets/{sweet_id}/restock",
        json={"quantity": 50},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["quantity"] == 60
