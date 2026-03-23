from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from jose import JWTError, jwt
from bson import ObjectId

app = FastAPI(title="Grading Service")

MONGO_URI = "mongodb+srv://fernandobap:bapfdo2002@cluster0.ut76b.mongodb.net/?appName=Cluster0"
client = AsyncIOMotorClient(MONGO_URI)
db = client["university_db"]
collection = db["grades"]

SECRET_KEY = "supersecretkeychangeme"
ALGORITHM = "HS256"
security = HTTPBearer()

async def get_current_user(cred: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(cred.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return str(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

class Grade(BaseModel):
    id: Optional[str] = None
    submission_id: str
    student_id: str
    course_id: str          # ← Added so course_grades works
    score: float
    feedback: Optional[str] = None
    graded_at: datetime = Field(default_factory=datetime.utcnow)

@app.post("/api/grades", response_model=Grade)
async def add_grade(g: Grade, _: str = Depends(get_current_user)):
    doc = g.dict()
    result = await collection.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    del doc["_id"]
    return doc

@app.get("/api/grades/student/{student_id}", response_model=List[Grade])
async def student_grades(student_id: str, _: str = Depends(get_current_user)):
    grades = []
    async for doc in collection.find({"student_id": student_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        grades.append(doc)
    return grades

@app.get("/api/grades/course/{course_id}", response_model=List[Grade])
async def course_grades(course_id: str, _: str = Depends(get_current_user)):
    grades = []
    async for doc in collection.find({"course_id": course_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        grades.append(doc)
    return grades

@app.put("/api/grades/{grade_id}", response_model=Grade)
async def update_grade(grade_id: str, update: Grade, _: str = Depends(get_current_user)):
    update_dict = {k: v for k, v in update.dict().items() if v is not None}
    result = await collection.update_one({"_id": ObjectId(grade_id)}, {"$set": update_dict})
    if result.matched_count == 0: raise HTTPException(404, "Not found")
    doc = await collection.find_one({"_id": ObjectId(grade_id)})
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    return doc