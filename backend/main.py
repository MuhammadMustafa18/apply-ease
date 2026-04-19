from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from resume_parser import parse_resume
from fastapi import Form, UploadFile, File
import os
import shutil
from pathlib import Path

# Load .env from root
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

from db import init_db
from graph import graph

app = FastAPI(title="Apply-Ease API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class EvaluateRequest(BaseModel):
    job_description: str
    cv_content: str

@app.get("/")
def read_root():
    return {"message": "Welcome to Apply-Ease API", "status": "online"}

@app.on_event("startup")
def startup():
    init_db()

@app.post("/evaluate")
def evaluate(req: EvaluateRequest):
    state = {
        "job_description": req.job_description,
        "cv_content": req.cv_content
    }
    result = graph.invoke(state)
    return result

@app.post("/parse-resume-text")
async def parse_resume_text(text: str = Form(...)):
    result = parse_resume(raw_text=text)
    return {
        "status": "success",
        "data": result
    }

@app.post("/parse-resume-file")
async def parse_resume_file(file: UploadFile = File(...)):
    file_location = f"uploads/{file.filename}"
    os.makedirs("uploads", exist_ok=True)
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    result = parse_resume(file_path=file_location)
    return {
        "status": "success",
        "filename": file.filename,
        "data": result
    }

@app.post("/resumes")
async def save_resume(data: dict):
    from db import insert_resume
    import json
    resume_name = data.get("name") or "Professional Resume"
    resume_id = insert_resume(
        name=resume_name,
        content_json=json.dumps(data)
    )
    return {
        "status": "success",
        "id": resume_id,
        "name": resume_name
    }

@app.get("/resumes")
async def get_resumes():
    from db import get_all_resumes
    rows = get_all_resumes()
    return [{
        "id": r["id"],
        "name": r["name"],
        "content": r["content"],
        "created_at": r["created_at"],
        "default": bool(r["default_resume"])
    } for r in rows]

@app.post("/resumes/{resume_id}/set-default")
async def set_default(resume_id: int):
    from db import set_default_resume
    set_default_resume(resume_id)
    return {"status": "success"}

@app.get("/resumes/default")
async def get_default():
    from db import get_default_resume
    row = get_default_resume()
    if not row:
        return {"status": "error", "message": "No default resume set."}
    return {
        "id": row["id"],
        "name": row["name"],
        "content": row["content"],
        "created_at": row["created_at"],
        "default": True
    }