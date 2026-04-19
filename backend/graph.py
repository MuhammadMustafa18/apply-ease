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
    llm = ChatGroq(model="meta-llama/llama-4-scout-17b-16e-instruct", temperature=0.1)
    prompt = f"""You are a senior career advisor. Evaluate the CV against the Job Description.
Return ONLY raw JSON. No introductory text, no markdown code blocks, just pure JSON.

Desired JSON Format:
{{
  "score": float (0.0 to 5.0),
  "grade": string (A+, A, B, C, D, or F),
  "summary": string (one-line professional advisor summary)
}}

CV:
{state['cv_content']}

JD:
{state['job_description']}"""
    
    try:
        response = llm.invoke(prompt)
        text = response.content.strip()
        
        # Robustly extract JSON if wrapped in code blocks
        import json
        import re
        
        json_match = re.search(r'(\{.*\})', text, re.DOTALL)
        if json_match:
            text = json_match.group(1)
            
        data = json.loads(text)
        return {
            "evaluation_score": float(data.get("score", 0)),
            "evaluation_grade": str(data.get("grade", "N/A")),
            "evaluation_summary": str(data.get("summary", "Analysis completed."))
        }
    except Exception as e:
        print(f"Error in evaluate_job: {e}")
        return {
            "evaluation_score": 0.0,
            "evaluation_grade": "N/A",
            "evaluation_summary": "Error parsing advisor response. Please try again."
        }

# Build graph
builder = StateGraph(CareerState)
builder.add_node("evaluate", evaluate_job)
builder.set_entry_point("evaluate")
builder.add_edge("evaluate", END)
graph = builder.compile()