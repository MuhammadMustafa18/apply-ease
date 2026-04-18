from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
import os

class CareerState(TypedDict):
    job_description: str
    cv_content: Optional[str]
    evaluation_score: Optional[float]
    evaluation_grade: Optional[str]
    evaluation_summary: Optional[str]

# Simple evaluator node
def evaluate_job(state: CareerState) -> dict:
    llm = ChatGroq(model="meta-llama/llama-4-scout-17b-16e-instruct", temperature=0.2)
    prompt = f"""You are a career advisor. Given the CV and job description, provide:
- Score (0.0 to 5.0)
- Grade (A/B/C/D/F)
- One line summary of fit

CV: {state['cv_content']}
JD: {state['job_description']}

Respond in JSON format: {{"score": float, "grade": str, "summary": str}}"""
    
    response = llm.invoke(prompt)
    # Parse JSON (simplified; use json.loads in real code)
    import json
    data = json.loads(response.content)
    return {
        "evaluation_score": data["score"],
        "evaluation_grade": data["grade"],
        "evaluation_summary": data["summary"]
    }

# Build graph
builder = StateGraph(CareerState)
builder.add_node("evaluate", evaluate_job)
builder.set_entry_point("evaluate")
builder.add_edge("evaluate", END)
graph = builder.compile()