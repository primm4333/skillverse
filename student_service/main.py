from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from jose import JWTError, jwt
from passlib.context import CryptContext
from bson import ObjectId

app = FastAPI(title="Student Service")

MONGO_URI = "mongodb+srv://fernandobap:bapfdo2002@cluster0.ut76b.mongodb.net/?appName=Cluster0"
client = AsyncIOMotorClient(MONGO_URI)
db = client["university_db"]
collection = db["students"]

SECRET_KEY = "supersecretkeychangeme"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

class StudentBase(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None

class StudentCreate(StudentBase):
    password: str

class Student(StudentBase):
    id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class StudentLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

def get_password_hash(pwd: str): return pwd_context.hash(pwd)
def verify_password(plain: str, hashed: str): return pwd_context.verify(plain, hashed)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(cred: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(cred.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return str(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.post("/api/students", response_model=Student, status_code=201)
async def register(student: StudentCreate):
    if await collection.find_one({"email": student.email}):
        raise HTTPException(400, "Email already exists")
    doc = student.dict()
    doc["hashed_password"] = get_password_hash(student.password)
    del doc["password"]
    doc["created_at"] = datetime.utcnow()
    result = await collection.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    del doc["_id"]
    del doc["hashed_password"]
    return doc

@app.post("/api/students/login", response_model=Token)
async def login(login_data: StudentLogin):
    user = await collection.find_one({"email": login_data.email})
    if not user or not verify_password(login_data.password, user["hashed_password"]):
        raise HTTPException(401, "Invalid credentials")
    token = create_access_token({"sub": str(user["_id"])})
    return {"access_token": token}

@app.get("/api/students/{student_id}", response_model=Student)
async def get_student(student_id: str, _: str = Depends(get_current_user)):
    doc = await collection.find_one({"_id": ObjectId(student_id)})
    if not doc: raise HTTPException(404, "Not found")
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    doc.pop("hashed_password", None)
    return doc

@app.put("/api/students/{student_id}", response_model=Student)
async def update_student(student_id: str, update: StudentBase, _: str = Depends(get_current_user)):
    update_dict = {k: v for k, v in update.dict().items() if v is not None}
    result = await collection.update_one({"_id": ObjectId(student_id)}, {"$set": update_dict})
    if result.matched_count == 0: raise HTTPException(404, "Not found")
    return await get_student(student_id, "")

@app.delete("/api/students/{student_id}")
async def delete_student(student_id: str, _: str = Depends(get_current_user)):
    result = await collection.delete_one({"_id": ObjectId(student_id)})
    if result.deleted_count == 0: raise HTTPException(404, "Not found")
    return {"message": "Student deactivated"}