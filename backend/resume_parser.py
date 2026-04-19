import json
import docx2txt
import pdfplumber
from typing import List, Optional, Union

from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from dotenv import load_dotenv
load_dotenv()
# -------------------- SCHEMA --------------------

class Basics(BaseModel):
    name: Optional[str] = ""
    phone: Optional[str] = ""
    email: Optional[str] = ""
    linkedin: Optional[str] = ""
    github: Optional[str] = ""


class Education(BaseModel):
    title: str = ""
    location: str = ""
    subtitle: str = ""
    date: str = ""
    points: List[str] = []


class Experience(BaseModel):
    title: str = ""
    location: str = ""
    subtitle: str = ""
    date: str = ""
    points: List[str] = []


class Project(BaseModel):
    title: str = ""
    tech: str = ""
    date: str = ""
    points: List[str] = []


class Skill(BaseModel):
    category: str
    items: List[str]


class Resume(BaseModel):
    name: str = ""
    basics: Basics = Field(default_factory=Basics)
    education: List[Education] = []
    experience: List[Experience] = []
    projects: List[Project] = []
    skills: List[Skill] = []
    awards: List[str] = []


# -------------------- TEXT EXTRACTION --------------------

def extract_text_from_pdf(file_path):
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text += page.extract_text() or ""
    return text


def extract_text_from_docx(file_path):
    return docx2txt.process(file_path)
    


def extract_text(file_path):
    if file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    elif file_path.endswith(".docx"):
        return extract_text_from_docx(file_path)
    else:
        raise ValueError("Unsupported file format")


# -------------------- LLM SETUP --------------------

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

structured_llm = llm.with_structured_output(Resume)


def call_llm_for_parsing(text: str) -> dict:
    prompt = f"""
    Extract resume into structured format.

    Definitions:
    - 'name': A concise professional title for this resume. DO NOT include the candidate's name. Identify the primary focus (e.g., 'AI Engineer', 'Data Scientist'). If there is a dominant niche framework or language, include it (e.g., 'Web Developer (Next.js)', 'Backend Engineer (Python/FastAPI)').
    - Education/Experience 'title': The degree or job role.
    - Education/Experience 'subtitle': The university or company name.
    - Education/Experience 'location': The city/state or 'Remote'.
    - Education/Experience 'date': The timeline (e.g. 'Aug 2023 – Present').
    - Project 'tech': Comma-separated list of technologies used.

    Rules:
    - No LaTeX, NO double asterisks for bolding.
    - Keep bullet points concise (1 line).
    - Preserve metrics (%, numbers).
    - Fill ALL object properties. If data is missing, use "".
    - Return structured data.
    - For 'skills', 'items' MUST be a List[str].

    Resume Content:
    {text}
    """

    try:
        result = structured_llm.invoke(prompt)
        return result.model_dump()
    except Exception as e:
        print("LLM parsing failed:", e)

        # fallback minimal structure
        return Resume(basics=Basics()).model_dump()


# -------------------- MAIN PARSER --------------------

def parse_resume(
    file_path: Optional[str] = None,
    raw_text: Optional[str] = None
) -> dict:
    """
    Supports:
    - file upload (PDF/DOCX)
    - direct pasted text
    """

    if raw_text:
        text = raw_text
    elif file_path:
        text = extract_text(file_path)
    else:
        raise ValueError("Provide either file_path or raw_text")

    structured_data = call_llm_for_parsing(text)
    return structured_data


# -------------------- TEST --------------------

if __name__ == "__main__":
    # Option 1: file
    # data = parse_resume(file_path="sample_resume.pdf")

    # Option 2: pasted text
    sample_text = """
    Muhammad Mustafa
    React Developer with experience in Next.js and backend systems.
    Built Redbus Karachi project.
    """

    data = parse_resume(raw_text=sample_text)

    print(json.dumps(data, indent=2))