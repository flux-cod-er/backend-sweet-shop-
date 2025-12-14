from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import os
import logging
from pathlib import Path
from typing import List, Optional
import uuid
from datetime import timedelta

from models import (
    UserCreate, User, Token, SweetCreate, Sweet, SweetUpdate,
    PurchaseRequest, RestockRequest
)
from auth import (
    get_password_hash, authenticate_user, create_access_token,
    get_current_user, get_current_admin_user, ACCESS_TOKEN_EXPIRE_MINUTES
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Dependency to get database
async def get_db() -> AsyncIOMotorDatabase:
    return db

# ============ AUTH ROUTES ============
@api_router.post("/auth/register", response_model=User, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, database: AsyncIOMotorDatabase = Depends(get_db)):
    # Check if user already exists
    existing_user = await database.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    user_id = str(uuid.uuid4())
    hashed_password = get_password_hash(user_data.password)
    
    user_doc = {
        "id": user_id,
        "name": user_data.name,
        "email": user_data.email,
        "hashed_password": hashed_password,
        "is_admin": False
    }
    
    await database.users.insert_one(user_doc)
    
    return User(id=user_id, name=user_data.name, email=user_data.email, is_admin=False)

@api_router.post("/auth/login", response_model=Token)
async def login(email: str, password: str, database: AsyncIOMotorDatabase = Depends(get_db)):
    user = await authenticate_user(database, email, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@api_router.get("/auth/me", response_model=User)
async def read_users_me(database: AsyncIOMotorDatabase = Depends(get_db), current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db))):
    return current_user

# ============ SWEET ROUTES ============
@api_router.post("/sweets", response_model=Sweet, status_code=status.HTTP_201_CREATED)
async def create_sweet(
    sweet_data: SweetCreate,
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db))
):
    # Check if sweet name already exists
    existing_sweet = await database.sweets.find_one({"name": sweet_data.name})
    if existing_sweet:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sweet with this name already exists"
        )
    
    sweet_id = str(uuid.uuid4())
    sweet_doc = {
        "id": sweet_id,
        **sweet_data.model_dump()
    }
    
    await database.sweets.insert_one(sweet_doc)
    
    return Sweet(id=sweet_id, **sweet_data.model_dump())

@api_router.get("/sweets", response_model=List[Sweet])
async def get_sweets(
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db))
):
    sweets = await database.sweets.find({}, {"_id": 0}).to_list(1000)
    return sweets

@api_router.get("/sweets/search", response_model=List[Sweet])
async def search_sweets(
    name: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db))
):
    query = {}
    
    if name:
        query["name"] = {"$regex": name, "$options": "i"}
    
    if category:
        query["category"] = {"$regex": category, "$options": "i"}
    
    if min_price is not None or max_price is not None:
        query["price"] = {}
        if min_price is not None:
            query["price"]["$gte"] = min_price
        if max_price is not None:
            query["price"]["$lte"] = max_price
    
    sweets = await database.sweets.find(query, {"_id": 0}).to_list(1000)
    return sweets

@api_router.get("/sweets/{sweet_id}", response_model=Sweet)
async def get_sweet(
    sweet_id: str,
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db))
):
    sweet = await database.sweets.find_one({"id": sweet_id}, {"_id": 0})
    if not sweet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sweet not found"
        )
    return sweet

@api_router.put("/sweets/{sweet_id}", response_model=Sweet)
async def update_sweet(
    sweet_id: str,
    sweet_data: SweetUpdate,
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db))
):
    # Check if sweet exists
    existing_sweet = await database.sweets.find_one({"id": sweet_id})
    if not existing_sweet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sweet not found"
        )
    
    # If updating name, check uniqueness
    if sweet_data.name and sweet_data.name != existing_sweet.get("name"):
        name_exists = await database.sweets.find_one({"name": sweet_data.name})
        if name_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sweet with this name already exists"
            )
    
    # Update only provided fields
    update_data = sweet_data.model_dump(exclude_unset=True)
    if update_data:
        await database.sweets.update_one(
            {"id": sweet_id},
            {"$set": update_data}
        )
    
    updated_sweet = await database.sweets.find_one({"id": sweet_id}, {"_id": 0})
    return updated_sweet

@api_router.delete("/sweets/{sweet_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sweet(
    sweet_id: str,
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db)),
    admin_user: User = Depends(lambda cu=Depends(lambda cred=Depends(): get_current_user(cred, db)): get_current_admin_user(cu))
):
    result = await database.sweets.delete_one({"id": sweet_id})
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sweet not found"
        )
    return None

# ============ INVENTORY ROUTES ============
@api_router.post("/sweets/{sweet_id}/purchase", response_model=Sweet)
async def purchase_sweet(
    sweet_id: str,
    purchase_data: PurchaseRequest,
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db))
):
    sweet = await database.sweets.find_one({"id": sweet_id})
    if not sweet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sweet not found"
        )
    
    if sweet["quantity"] < purchase_data.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not enough quantity available"
        )
    
    new_quantity = sweet["quantity"] - purchase_data.quantity
    await database.sweets.update_one(
        {"id": sweet_id},
        {"$set": {"quantity": new_quantity}}
    )
    
    updated_sweet = await database.sweets.find_one({"id": sweet_id}, {"_id": 0})
    return updated_sweet

@api_router.post("/sweets/{sweet_id}/restock", response_model=Sweet)
async def restock_sweet(
    sweet_id: str,
    restock_data: RestockRequest,
    database: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(lambda cred=Depends(): get_current_user(cred, db)),
    admin_user: User = Depends(lambda cu=Depends(lambda cred=Depends(): get_current_user(cred, db)): get_current_admin_user(cu))
):
    sweet = await database.sweets.find_one({"id": sweet_id})
    if not sweet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sweet not found"
        )
    
    new_quantity = sweet["quantity"] + restock_data.quantity
    await database.sweets.update_one(
        {"id": sweet_id},
        {"$set": {"quantity": new_quantity}}
    )
    
    updated_sweet = await database.sweets.find_one({"id": sweet_id}, {"_id": 0})
    return updated_sweet

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
