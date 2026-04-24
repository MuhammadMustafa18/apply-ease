from typing import TypedDict, Optional, List
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
import os
import json
import re


class CareerState(TypedDict):
    job_description: str
    cv_content: Optional[str]
    evaluation_score: Optional[float]
    evaluation_grade: Optional[str]
    evaluation_summary: Optional[str]
    evaluation_criteria: Optional[list]
    evaluation_advice: Optional[str]
    suggested_resumes: Optional[list] # Initial shortlist of IDs
    attempts: Optional[List[dict]]     # List of all evaluations tried
    winner_name: Optional[str]        # Name of the best resume found
    generated_cv: Optional[dict]      # Synthesized structured ATS resume if all < 4.0

def score_to_grade(score: float) -> str:
    if score >= 4.5: return "A+"
    if score >= 4.0: return "A"
    if score >= 3.5: return "B"
    if score >= 3.0: return "C"
    if score >= 2.0: return "D"
    return "F"

def _run_evaluation(cv_content: str, jd: str) -> dict:
    """Core evaluation logic shared between nodes."""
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
{cv_content}

JD:
{jd}"""
    
    try:
        response = llm.invoke(prompt)
        text = response.content.strip()
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            text = json_match.group(0)
            
        data = json.loads(text)
        score = float(data.get("score", 0))
        
        return {
            "score": score,
            "grade": score_to_grade(score),
            "summary": str(data.get("summary", "Analysis completed.")),
            "criteria": data.get("criteria", [])
        }
    except Exception as e:
        print(f"Error in _run_evaluation: {e}")
        return {
            "score": 0.0,
            "grade": "F",
            "summary": "Error parsing advisor response.",
            "criteria": []
        }

def evaluate_job(state: CareerState) -> dict:
    """Initial evaluation of the default resume."""
    result = _run_evaluation(state['cv_content'], state['job_description'])
    
    # Initial attempt record
    initial_attempt = {
        "name": "Initial Resume",
        "score": result['score'],
        "grade": result['grade'],
        "summary": result['summary'],
        "criteria": result['criteria']
    }

    return {
        "evaluation_score": result['score'],
        "evaluation_grade": result['grade'],
        "evaluation_summary": result['summary'],
        "evaluation_criteria": result['criteria'],
        "attempts": [initial_attempt],
        "winner_name": "Initial Resume"
    }

def shortlist_alternates(state: CareerState) -> dict:
    from db import get_all_resumes
    
    if state.get("evaluation_score", 0) >= 4.0:
        return {"suggested_resumes": []}

    try:
        all_resumes = get_all_resumes()
        # Filter out obvious duplicates or just get small names for selection
        resume_options = [{"id": r["id"], "name": r["name"]} for r in all_resumes]
        
        if len(resume_options) <= 1:
            return {"suggested_resumes": []}

        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.1)
        prompt = f"""You are a career consultant.
JD: {state['job_description']}

Shortlist top 3 alternate resumes by name that could score HIGHER than the current one.
Resumes: {json.dumps(resume_options)}

Return ONLY JSON array of objects with 'id' and 'name'."""
        
        response = llm.invoke(prompt)
        json_match = re.search(r'\[.*\]', response.content.strip(), re.DOTALL)
        if json_match:
            suggestions = json.loads(json_match.group(0))
            return {"suggested_resumes": suggestions[:3]}
            
    except Exception as e:
        print(f"Error in shortlist: {e}")
    return {"suggested_resumes": []}

def optimize_matching(state: CareerState) -> dict:
    """Iteratively apply shortlisted resumes and find the best match."""
    from db import get_resume
    
    candidates = state.get("suggested_resumes", [])
    if not candidates:
        # Finalize advice for the single attempt
        score = state['evaluation_score']
        advice = "Below 2.5 → Job hi suitable nahi, leave it"
        if score >= 4.0: advice = "4.0+ → Strong match"
        elif score >= 2.5: advice = "2.5 – 3.9 → Middle ground — resume optimize karo"
        return {"evaluation_advice": advice}

    best_score = state['evaluation_score']
    best_result = {
        "evaluation_score": state['evaluation_score'],
        "evaluation_grade": state['evaluation_grade'],
        "evaluation_summary": state['evaluation_summary'],
        "evaluation_criteria": state['evaluation_criteria'],
        "winner_name": "Initial Resume"
    }
    all_attempts = list(state.get("attempts", []))

    for cand in candidates:
        row = get_resume(cand['id'])
        if not row: continue
        
        eval_res = _run_evaluation(row['content'], state['job_description'])
        
        attempt = {
            "name": cand['name'],
            "score": eval_res['score'],
            "grade": eval_res['grade'],
            "summary": eval_res['summary'],
            "criteria": eval_res.get('criteria', [])
        }
        all_attempts.append(attempt)
        
        if eval_res['score'] > best_score:
            best_score = eval_res['score']
            best_result = {
                "evaluation_score": eval_res['score'],
                "evaluation_grade": eval_res['grade'],
                "evaluation_summary": eval_res['summary'],
                "evaluation_criteria": eval_res['criteria'],
                "winner_name": cand['name']
            }
            
            # Auto-Stop Strategy: If we found a Strong Match, stop testing remaining variants
            if best_score >= 4.0:
                print(f"Early exit: {cand['name']} achieved a {best_score}/5.0 score.")
                break

    # Strategic Advice based on the BEST score found
    advice = "Below 2.5 → Job hi suitable nahi, leave it"
    if best_score >= 4.0:
        advice = "4.0+ → Strong match"
    elif best_score >= 2.5:
        advice = "2.5 – 3.9 → Middle ground — resume optimize karo, highlight better"

    return {
        **best_result,
        "attempts": all_attempts,
        "evaluation_advice": advice
    }

def synthesize_resume(state: CareerState) -> dict:
    """Fallback node to aggressively synthesize a perfect ATS CV if nothing scored >= 4.0."""
    from resume_parser import Resume
    from langchain_groq import ChatGroq
    from pathlib import Path
    
    # 1. Load ground truth
    profile_path = Path(__file__).parent.parent / "data" / "profile.md"
    profile_content = profile_path.read_text(encoding='utf-8') if profile_path.exists() else "No master profile provided."
    
    # 2. Extract variants' texts
    from db import get_resume
    variant_texts = []
    candidates = state.get("suggested_resumes", [])
    for cand in candidates:
        row = get_resume(cand['id'])
        if row: variant_texts.append(f"--- Variant: {cand['name']} ---\n{row['content']}")
        
    variants_joined = "\n".join(variant_texts)
    
    # 3. Create synthesis prompt
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.2)
    structured_llm = llm.with_structured_output(Resume)
    
    prompt = f"""You are an elite ATS resume writer and engineering career coach.
The candidate applied for a job but their existing resumes scored poorly (< 4.0).
You MUST synthesize a completely new, hyper-optimized resume that achieves a perfect 5.0 score for THIS specific Job Description.

Job Description:
{state['job_description']}

Master Career Profile (Ground Truth):
{profile_content}

Existing Resume Context (for framing experiences):
--- Default Resume ---
{state.get('cv_content', '')}
{variants_joined}

Rules:
1. Merge the absolute best bullet points, tech stack inclusions, and project framing from the Profile and existing Resumes.
2. Tailor every point specifically to hit keywords present in the JD.
3. Keep bullet points concise (1 line) and highly metric-driven.
4. Fill ALL object properties. If data is missing, use "".
5. Output strict JSON matching the schema precisely.
6. The format must match the input format of the Resume.
"""
    try:
        result = structured_llm.invoke(prompt)
        return {"generated_cv": result.model_dump()}
    except Exception as e:
        print(f"Error in synthesize_resume: {e}")
        return {"generated_cv": None}

def should_synthesize(state: CareerState) -> str:
    """Conditional edge deciding if we need synthetic generation."""
    if state.get("evaluation_score", 0) < 4.0:
        return "synthesize"
    return END

# Build graph
builder = StateGraph(CareerState)
builder.add_node("evaluate", evaluate_job)
builder.add_node("shortlist", shortlist_alternates)
builder.add_node("optimize", optimize_matching)
builder.add_node("synthesize", synthesize_resume)

builder.set_entry_point("evaluate")
builder.add_edge("evaluate", "shortlist")
builder.add_edge("shortlist", "optimize")
builder.add_conditional_edges("optimize", should_synthesize)
builder.add_edge("synthesize", END)
graph = builder.compile()