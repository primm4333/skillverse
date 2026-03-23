from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from jose import JWTError, jwt
from bson import ObjectId

app = FastAPI(title="Course Service")

MONGO_URI = "mongodb+srv://fernandobap:bapfdo2002@cluster0.ut76b.mongodb.net/?appName=Cluster0"
client = AsyncIOMotorClient(MONGO_URI)
db = client["university_db"]
collection = db["courses"]

SECRET_KEY = "supersecretkeychangeme"
ALGORITHM = "HS256"
security = HTTPBearer()

async def get_current_user(cred: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(cred.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return str(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

class Course(BaseModel):
    id: Optional[str] = None
    title: str
    description: Optional[str] = None
    department: str
    credits: int
    created_at: datetime = Field(default_factory=datetime.utcnow)

@app.post("/api/courses", response_model=Course)
async def create_course(course: Course, _: str = Depends(get_current_user)):
    doc = course.dict()
    result = await collection.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    del doc["_id"]
    return doc

@app.get("/api/courses", response_model=List[Course])
async def list_courses(_: str = Depends(get_current_user)):
    courses = []
    async for doc in collection.find({}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        courses.append(doc)
    return courses

@app.get("/api/courses/{course_id}", response_model=Course)
async def get_course(course_id: str, _: str = Depends(get_current_user)):
    doc = await collection.find_one({"_id": ObjectId(course_id)})
    if not doc: raise HTTPException(404, "Not found")
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    return doc

@app.put("/api/courses/{course_id}", response_model=Course)
async def update_course(course_id: str, update: Course, _: str = Depends(get_current_user)):
    update_dict = {k: v for k, v in update.dict().items() if v is not None}
    result = await collection.update_one({"_id": ObjectId(course_id)}, {"$set": update_dict})
    if result.matched_count == 0: raise HTTPException(404, "Not found")
    return await get_course(course_id, "")