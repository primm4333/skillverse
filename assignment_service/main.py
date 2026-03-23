from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from jose import JWTError, jwt
from bson import ObjectId

app = FastAPI(title="Assignment Service")

MONGO_URI = "mongodb+srv://fernandobap:bapfdo2002@cluster0.ut76b.mongodb.net/?appName=Cluster0"
client = AsyncIOMotorClient(MONGO_URI)
db = client["university_db"]
assignments = db["assignments"]
submissions = db["submissions"]

SECRET_KEY = "supersecretkeychangeme"
ALGORITHM = "HS256"
security = HTTPBearer()

async def get_current_user(cred: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(cred.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return str(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

class Assignment(BaseModel):
    id: Optional[str] = None
    course_id: str
    title: str
    description: Optional[str] = None
    deadline: datetime

class Submission(BaseModel):
    id: Optional[str] = None
    assignment_id: str
    student_id: str
    content: str

@app.post("/api/assignments", response_model=Assignment)
async def create_assignment(a: Assignment, _: str = Depends(get_current_user)):
    doc = a.dict()
    result = await assignments.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    del doc["_id"]
    return doc

@app.get("/api/assignments/course/{course_id}", response_model=List[Assignment])
async def course_assignments(course_id: str, _: str = Depends(get_current_user)):
    assigns = []
    async for doc in assignments.find({"course_id": course_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        assigns.append(doc)
    return assigns

@app.post("/api/assignments/{assignment_id}/submissions", response_model=Submission)
async def submit(assignment_id: str, sub: Submission, _: str = Depends(get_current_user)):
    doc = sub.dict()
    doc["assignment_id"] = assignment_id
    result = await submissions.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    del doc["_id"]
    return doc

@app.get("/api/assignments/{assignment_id}/submissions", response_model=List[Submission])
async def get_submissions(assignment_id: str, _: str = Depends(get_current_user)):
    subs = []
    async for doc in submissions.find({"assignment_id": assignment_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        subs.append(doc)
    return subs