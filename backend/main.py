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
    # Save to tracker
    # save_application(result)
    return result

@app.post("/parse-resume-text")
async def parse_resume_text(text: str = Form(...)):
    result = parse_resume(raw_text=text)
    return {
        "status": "success",
        "data": result
    }


# -----------------------------
# 2. FILE UPLOAD (PDF/DOCX)
# -----------------------------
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