from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from jose import JWTError, jwt
from bson import ObjectId

app = FastAPI(title="Feedback Service")

MONGO_URI = "mongodb+srv://fernandobap:bapfdo2002@cluster0.ut76b.mongodb.net/?appName=Cluster0"
client = AsyncIOMotorClient(MONGO_URI)
db = client["university_db"]
collection = db["feedbacks"]

SECRET_KEY = "supersecretkeychangeme"
ALGORITHM = "HS256"
security = HTTPBearer()

async def get_current_user(cred: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(cred.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return str(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

class Feedback(BaseModel):
    id: Optional[str] = None
    course_id: str
    student_id: str
    rating: int
    comment: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

@app.post("/api/feedbacks", response_model=Feedback)
async def submit_feedback(f: Feedback, _: str = Depends(get_current_user)):
    doc = f.dict()
    result = await collection.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    del doc["_id"]
    return doc

@app.get("/api/feedbacks/course/{course_id}", response_model=List[Feedback])
async def course_feedbacks(course_id: str, _: str = Depends(get_current_user)):
    feedbacks = []
    async for doc in collection.find({"course_id": course_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        feedbacks.append(doc)
    return feedbacks

@app.get("/api/feedbacks/student/{student_id}", response_model=List[Feedback])
async def student_feedbacks(student_id: str, _: str = Depends(get_current_user)):
    feedbacks = []
    async for doc in collection.find({"student_id": student_id}):
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        feedbacks.append(doc)
    return feedbacks

@app.put("/api/feedbacks/{feedback_id}", response_model=Feedback)
async def update_feedback(feedback_id: str, update: Feedback, _: str = Depends(get_current_user)):
    update_dict = {k: v for k, v in update.dict().items() if v is not None}
    result = await collection.update_one({"_id": ObjectId(feedback_id)}, {"$set": update_dict})
    if result.matched_count == 0: raise HTTPException(404, "Not found")
    doc = await collection.find_one({"_id": ObjectId(feedback_id)})
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    return doc