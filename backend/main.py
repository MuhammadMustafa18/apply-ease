from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Career-Ops API")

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