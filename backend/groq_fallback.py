from langchain_groq import ChatGroq

GROQ_FALLBACK_MODELS = [
    "llama-3.3-70b-versatile",
    "openai/gpt-oss-120b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
]

GROQ_FAST_FALLBACK_MODELS = [
    "llama-3.1-8b-instant",
    "openai/gpt-oss-120b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
]


def invoke_with_fallback(prompt: str, models=None, temperature: float = 0.1):
    """Invoke Groq models in order, falling back when one is rate-limited or fails."""
    model_list = models or GROQ_FALLBACK_MODELS
    errors = []

    for model in model_list:
        try:
            llm = ChatGroq(model=model, temperature=temperature)
            response = llm.invoke(prompt)
            if model != model_list[0]:
                print(f"[GROQ] Fallback succeeded with {model}")
            return response
        except Exception as e:
            errors.append(f"{model}: {e}")
            print(f"[GROQ] {model} failed: {e}")

    raise RuntimeError("All Groq models failed: " + " | ".join(errors))


def invoke_structured_with_fallback(prompt: str, schema, models=None, temperature: float = 0.1):
    """Invoke structured Groq output in order, falling back across models."""
    model_list = models or GROQ_FALLBACK_MODELS
    errors = []

    for model in model_list:
        try:
            llm = ChatGroq(model=model, temperature=temperature)
            response = llm.with_structured_output(schema).invoke(prompt)
            if model != model_list[0]:
                print(f"[GROQ] Structured fallback succeeded with {model}")
            return response
        except Exception as e:
            errors.append(f"{model}: {e}")
            print(f"[GROQ] Structured {model} failed: {e}")

    raise RuntimeError("All structured Groq models failed: " + " | ".join(errors))
