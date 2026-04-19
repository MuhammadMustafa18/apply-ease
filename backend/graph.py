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
    evaluation_criteria: Optional[list]
    evaluation_advice: Optional[str]
    suggested_resumes: Optional[list]

def score_to_grade(score: float) -> str:
    if score >= 4.5: return "A+"
    if score >= 4.0: return "A"
    if score >= 3.5: return "B"
    if score >= 3.0: return "C"
    if score >= 2.0: return "D"
    return "F"

# Simple evaluator node
def evaluate_job(state: CareerState) -> dict:
    # Using a high-capacity valid Groq model
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.1)
    
    prompt = f"""You are a senior technical recruiter. Evaluate the candidate's CV against the Job Description.

First, identify the 3-5 most critical requirements from the JD and assign them weights (must sum to 100%).
Then score the CV against each requirement.
Compute a final weighted score out of 5.0.

Return ONLY raw JSON, no markdown, no extra text:
{{
  "criteria": [
    {{"name": "string (Requirement Name)", "weight": int (0-100), "score": float (0-5), "reason": "string (Short catch)"}}
  ],
  "score": float (0.0 to 5.0, weighted average),
  "summary": "string (2-3 sentences: specific matched skills, notable gaps)"
}}

CV:
{state['cv_content']}

JD:
{state['job_description']}"""
    
    try:
        response = llm.invoke(prompt)
        text = response.content.strip()
        
        import json, re
        # Find the JSON object even if the model hallucinates surrounding text
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            text = json_match.group(0)
            
        data = json.loads(text)
        score = float(data.get("score", 0))
        
        # Strategic Advice based on score thresholds
        advice = "Below 2.5 → Job hi suitable nahi, leave it"
        if score >= 4.0:
            advice = "4.0+ → Strong match"
        elif score >= 2.5:
            advice = "2.5 – 3.9 → Middle ground — resume optimize karo, highlight better"

        return {
            "evaluation_score": score,
            "evaluation_grade": score_to_grade(score),
            "evaluation_summary": str(data.get("summary", "Analysis completed.")),
            "evaluation_criteria": data.get("criteria", []),
            "evaluation_advice": advice
        }
    except Exception as e:
        print(f"Error in evaluate_job: {e}")
        return {
            "evaluation_score": 0.0,
            "evaluation_grade": "F",
            "evaluation_summary": "Error parsing advisor response. Please try again.",
            "evaluation_criteria": [],
            "evaluation_advice": "Unable to provide clear advice due to parsing error."
        }


def shortlist_alternates(state: CareerState) -> dict:
    from db import get_all_resumes
    import json
    
    # Only shortlist if the current match isn't perfect
    if state.get("evaluation_score", 0) >= 4.8:
        return {"suggested_resumes": []}

    try:
        all_resumes = get_all_resumes()
        # Filter out current default if we can identify it (simplified for now by list)
        resume_options = [
            {"id": r["id"], "name": r["name"]} 
            for r in all_resumes
        ]
        
        if len(resume_options) <= 1:
            return {"suggested_resumes": []}

        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.1)
        
        prompt = f"""You are a career consultant. A user is applying for this Job Description:
{state['job_description']}

They just evaluated one resume, but we want to see if any of their OTHER resumes might be a better fit.
Here is a list of their available resume names/specializations:
{json.dumps(resume_options)}

Based ONLY on the names, shortlist the top 3 (max) alternates that sound most relevant to the JD.
Return ONLY a JSON array of objects with 'id' and 'name'. If none fit, return empty array [].
"""
        response = llm.invoke(prompt)
        text = response.content.strip()
        
        import re
        json_match = re.search(r'\[.*\]', text, re.DOTALL)
        if json_match:
            suggestions = json.loads(json_match.group(0))
            return {"suggested_resumes": suggestions[:3]}
            
    except Exception as e:
        print(f"Error in shortlist_alternates: {e}")
        
    return {"suggested_resumes": []}

# Build graph
builder = StateGraph(CareerState)
builder.add_node("evaluate", evaluate_job)
builder.add_node("shortlist", shortlist_alternates)

builder.set_entry_point("evaluate")
builder.add_edge("evaluate", "shortlist")
builder.add_edge("shortlist", END)
graph = builder.compile()