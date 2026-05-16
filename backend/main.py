from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from resume_parser import parse_resume
from fastapi import Form, UploadFile, File
from fastapi.responses import StreamingResponse
import os
import shutil
import json
import asyncio
from pathlib import Path
from gmail_fetch import fetch_jd_from_gmail
from direct_gmail import fetch_latest_email      # new function for indeed-filtered email
from indeed_extract import extract_all_indeed_urls, scrape_job_description, filter_job_description, extract_jd_from_email, extract_apply_url
from indeed_auth import login_to_indeed, get_session_status, clear_session
from playwright_apply import apply_to_job, apply_batch, check_session_valid

# Load .env from root
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

from db import init_db, check_job_exists, insert_application, update_application_status, get_all_applications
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

@app.get("/applications")
async def fetch_applications():
    rows = get_all_applications()
    return [dict(r) for r in rows]

@app.patch("/applications/{app_id}/status")
async def update_status(app_id: int, status_data: dict):
    # status_data should be like {"status": "applied"}
    status = status_data.get("status")
    if status:
        update_application_status(app_id, status)
    return {"status": "success"}

@app.post("/evaluate-from-indeed")
async def evaluate_from_indeed(query: str = "subject:(job OR internship OR \"new job\") from:indeed -thank -applied -submit"):
    from db import get_default_resume
    import re

    async def event_generator():
        # 1. Fetch latest email from Indeed
        yield f"data: {json.dumps({'status': 'progress', 'message': 'Reading latest Indeed email...'})}\n\n"
        email = fetch_latest_email(query=query)
        if not email:
            yield f"data: {json.dumps({'status': 'error', 'message': 'No job/internship email found from Indeed.'})}\n\n"
            return

        # 2. Extract ALL Indeed job URLs from email
        yield f"data: {json.dumps({'status': 'progress', 'message': 'Finding all job links in email: ' + email['subject'], 'email_body': email['body']})}\n\n"
        indeed_urls = extract_all_indeed_urls(email['body'], email.get('html_body', ''))
        if not indeed_urls:
            yield f"data: {json.dumps({'status': 'error', 'message': 'Could not find Indeed job links in email.'})}\n\n"
            return

        yield f"data: {json.dumps({'status': 'progress', 'message': f'Found {len(indeed_urls)} job(s) in email. Processing...'})}\n\n"

        # 3. Get default resume once
        row = get_default_resume()
        if not row:
            yield f"data: {json.dumps({'status': 'error', 'message': 'No default resume set.'})}\n\n"
            return

        # 4. Process each URL
        for i, indeed_url in enumerate(indeed_urls):
            # Extract job key for deduplication
            jk_match = re.search(r'jk=([a-zA-Z0-9]+)', indeed_url)
            job_key = jk_match.group(1) if jk_match else None

            # Check if already evaluated
            if job_key and check_job_exists(job_key):
                yield f"data: {json.dumps({'status': 'progress', 'message': f'Skipping already evaluated job (jk={job_key})'})}\n\n"
                continue

            msg = f"Processing job {i+1}/{len(indeed_urls)}: {indeed_url[:80]}..."
            yield f"data: {json.dumps({'status': 'progress', 'message': msg})}\n\n"

            # Scrape JD
            jd_raw = await asyncio.to_thread(scrape_job_description, indeed_url)
            apply_url = await asyncio.to_thread(extract_apply_url, indeed_url)

            if not jd_raw or jd_raw == "__SCRAPING_FAILED__" or jd_raw == "__CLOUDFLARE_BLOCKED__":
                jd_content = extract_jd_from_email(email['body'])
            else:
                jd_content = filter_job_description(jd_raw)

            yield f"data: {json.dumps({'status': 'progress', 'message': f'Running AI evaluation for job {i+1}...'})}\n\n"

            # Evaluate
            state = {
                "job_description": jd_content,
                "cv_content": row["content"]
            }
            result = await asyncio.to_thread(graph.invoke, state)

            # Extract company/role from JD content
            company, role = "Unknown Company", "Unknown Role"
            if jd_content:
                # Try to extract from JD content
                # Look for job title patterns
                title_match = re.search(r'(?:Job Title|Position|Title|Role)[:\s]*([^\n]+)', jd_content, re.IGNORECASE)
                if title_match:
                    role = title_match.group(1).strip()

                # Look for company name
                company_match = re.search(r'(?:Company|Employer|Hiring)[:\s]*([^\n]+)', jd_content, re.IGNORECASE)
                if company_match:
                    company = company_match.group(1).strip()

                # Fallback: try first line of JD as role
                if role == "Unknown Role":
                    first_line = jd_content.strip().split('\n')[0]
                    if first_line and len(first_line) < 100:
                        role = first_line.strip()

                # Fallback: try to find company near Indeed links or in the email body
                if company == "Unknown Company":
                    email_lines = email['body'].split('\n')
                    for line in email_lines:
                        # Look for Indeed job title patterns in email
                        if 'indeed' in line.lower() or 'job' in line.lower():
                            # Clean up and extract
                            cleaned = re.sub(r'https?://[^\s]+', '', line).strip()
                            if cleaned and len(cleaned) > 2 and len(cleaned) < 150:
                                role = cleaned
                                break

            # Persist to DB
            insert_application(
                company=company,
                role=role,
                job_description=jd_content,
                job_key=job_key,
                indeed_url=indeed_url,
                apply_url=apply_url,
                score=result.get('evaluation_score'),
                grade=result.get('evaluation_grade'),
                summary=result.get('evaluation_summary'),
                advice=result.get('evaluation_advice'),
                criteria=result.get('evaluation_criteria'),
                tailored_resume=result.get('generated_cv'),
                resume_id=row['id']
            )

            yield f"data: {json.dumps({
                'status': 'progress',
                'message': 'Job ' + str(i+1) + ' saved! Score: ' + str(result.get('evaluation_score', 'N/A')),
                'job_saved': {
                    'role': role,
                    'company': company,
                    'grade': result.get('evaluation_grade'),
                    'summary': result.get('evaluation_summary'),
                    'advice': result.get('evaluation_advice'),
                    'indeed_url': indeed_url,
                    'apply_url': apply_url,
                    'job_description': jd_content[:500] if jd_content else None,
                    'score': result.get('evaluation_score')
                }
            })}\n\n"

        yield f"data: {json.dumps({'status': 'success', 'message': f'Evaluated {len(indeed_urls)} job(s) from email'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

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

# ==================== Indeed Auth ====================

class IndeedLoginRequest(BaseModel):
    # Empty - login now uses Google OAuth automatically
    pass

@app.post("/indeed/login")
def indeed_login(req: IndeedLoginRequest = None):
    """Login to Indeed via Google OAuth and store session"""
    import traceback
    try:
        result = login_to_indeed()
        return result
    except Exception as e:
        traceback.print_exc()
        return {"success": False, "error": "Unhandled: " + str(e)}

@app.get("/indeed/status")
def indeed_status():
    """Check Indeed login status"""
    return get_session_status()

@app.post("/indeed/logout")
def indeed_logout():
    """Clear Indeed session"""
    clear_session()
    return {"status": "success"}

# ==================== Agentic Browser (LLM-driven) ====================

@app.post("/indeed/agentic-read")
async def agentic_read(req: dict):
    """
    Navigate to a job page using Playwright + LLM agent.
    Body: {"job_url": "...", "task": "...", "auto_apply": false}
    Returns: {"success": true/false, "content": "...", "error": "...", "url": "..."}
    """
    from browser_agent import agentic_read_job_page
    job_url = req.get("job_url")
    task = req.get("task")
    auto_apply = req.get("auto_apply", False)
    if not job_url:
        return {"success": False, "error": "job_url required"}
    result = await asyncio.to_thread(agentic_read_job_page, job_url, task, auto_apply)
    return result
