from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from resume_parser import parse_resume
from fastapi import Form, UploadFile, File
import os
import shutil
from pathlib import Path
from gmail_fetch import fetch_jd_from_gmail
from direct_gmail import fetch_latest_email      # new function for indeed-filtered email
from indeed_extract import extract_indeed_url, scrape_job_description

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

@app.post("/evaluate-from-indeed")
async def evaluate_from_indeed(query: str = "subject:(job OR internship) from:indeed"):
    from db import get_default_resume
    
    # 1. Fetch latest email from Indeed
    email = fetch_latest_email(query=query)
    if not email:
        return {"status": "error", "message": "No job/internship email found from Indeed."}
    
    # 2. Extract Indeed job URL using LLM
    indeed_url = extract_indeed_url(email['body'])
    if not indeed_url:
        return {"status": "error", "message": "Could not find Indeed job link in email."}
    
    # 3. Scrape JD with Firecrawl
    jd_content = scrape_job_description(indeed_url)
    if not jd_content:
        return {"status": "error", "message": "Failed to scrape job description from Indeed."}
    
    # 4. Get default resume
    row = get_default_resume()
    if not row:
        return {"status": "error", "message": "No default resume set."}
    
    # 5. Evaluate using existing graph
    state = {
        "job_description": jd_content,
        "cv_content": row["content"]
    }
    result = graph.invoke(state)
    
    # 6. Add metadata
    result["indeed_url"] = indeed_url
    result["email_subject"] = email['subject']
    result["email_sender"] = email['sender']
    result["email_date"] = email['date']
    
    return result

@app.post("/evaluate-from-gmail")
def evaluate_from_gmail():
    from db import get_default_resume
    import json

    jd = fetch_jd_from_gmail(query="subject:job")

    row = get_default_resume()
    if not row:
        return {"status": "error", "message": "No default resume set."}

    state = {
        "job_description": jd,
        "cv_content": row["content"]
    }
    result = graph.invoke(state)
    return result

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


profile_path = Path(__file__).parent.parent / "data" / "profile.md"

DEFAULT_PROFILE = """# Profile — Muhammad Mustafa

## Core skills
- LangGraph, LangChain, FastAPI, RAG pipelines
- Python, TypeScript, Next.js
...

## Projects (with impact)
- AI Voice Banking Agent: LangGraph + ChromaDB + MCP, real-time intent routing...
- Neighbourly: H3 spatial indexing, Upstash Redis, 3-stage geolocation...

## Experience highlights
- Freelance: 50k records/day scraping pipelines, 40% error reduction
...

## Soft skills / working style
- Builder mindset, ships fast, works with ambiguous requirements
...

## What I'm targeting
- AI engineering roles, agentic systems, RAG/LLM infra
- Open to: remote, full-time

## What I won't do
- Pure frontend, non-AI roles
"""

class ProfileRequest(BaseModel):
    content: str

@app.get("/profile")
def get_profile():
    if not profile_path.exists():
        profile_path.parent.mkdir(exist_ok=True)
        profile_path.write_text(DEFAULT_PROFILE, encoding='utf-8')
    return {"content": profile_path.read_text(encoding='utf-8')}

@app.post("/profile")
def save_profile(req: ProfileRequest):
    profile_path.parent.mkdir(exist_ok=True)
    profile_path.write_text(req.content, encoding='utf-8')
    return {"status": "success"}