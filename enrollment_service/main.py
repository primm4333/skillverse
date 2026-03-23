from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from jose import JWTError, jwt
from bson import ObjectId

app = FastAPI(title="Enrollment Service")

MONGO_URI = "mongodb+srv://fernandobap:bapfdo2002@cluster0.ut76b.mongodb.net/?appName=Cluster0"
client = AsyncIOMotorClient(MONGO_URI)
db = client["university_db"]
collection = db["enrollments"]

SECRET_KEY = "supersecretkeychangeme"
ALGORITHM = "HS256"
security = HTTPBearer()

async def get_current_user(cred: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(cred.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return str(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

class Enrollment(BaseModel):
    id: Optional[str] = None
    student_id: str
    course_id: str
    enrollment_date: datetime = Field(default_factory=datetime.utcnow)

@app.post("/api/enrollments", response_model=Enrollment)
async def enroll(enr: Enrollment, _: str = Depends(get_current_user)):
    doc = enr.dict()
    result = await collection.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    del doc["_id"]
    return doc

@app.get("/api/enrollments/student/{student_id}", response_model=List[Enrollment])
async def student_enrollments(student_id: str, _: str = Depends(get_current_user)):
    enrolls = []
    async for doc in collection.find({"student_id": student_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        enrolls.append(doc)
    return enrolls

@app.get("/api/enrollments/course/{course_id}", response_model=List[Enrollment])
async def course_enrollments(course_id: str, _: str = Depends(get_current_user)):
    enrolls = []
    async for doc in collection.find({"course_id": course_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        enrolls.append(doc)
    return enrolls

@app.delete("/api/enrollments/{enrollment_id}")
async def drop(enrollment_id: str, _: str = Depends(get_current_user)):
    result = await collection.delete_one({"_id": ObjectId(enrollment_id)})
    if result.deleted_count == 0: raise HTTPException(404, "Not found")
    return {"message": "Dropped"}