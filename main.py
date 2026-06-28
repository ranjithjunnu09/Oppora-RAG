import os
import re
import time
from typing import Optional

from anthropic import Anthropic
from fastapi import FastAPI, HTTPException, Security, status
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel
import uvicorn

from retrieve import retrieve, print_results
from prompt import SYSTEM_PROMPT, build_user_prompt
from config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL


# =====================================================
# ANTHROPIC CLIENT (LAZY SINGLETON)
# =====================================================

_client = None

def get_client():
    """Return a shared Anthropic client, creating it only when first needed."""
    global _client
    if _client is None:
        if not ANTHROPIC_API_KEY:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. "
                "Please add it to your .env file."
            )
        _client = Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


# =====================================================
# GENERATE EMAIL  (core RAG logic — used by both
#                  FastAPI endpoints and Streamlit)
# =====================================================

def generate_email(
    user_request: str,
    top_k: int = 5,
    email_type: str = None,
    industry: str = None,
    tone: str = None,
    verbose: bool = True
):
    if verbose:
        print("\nRetrieving documents...")

    retrieved_docs = retrieve(
        query=user_request,
        top_k=top_k,
        email_type=email_type,
        industry=industry,
        tone=tone,
        verbose=verbose
    )

    if verbose:
        print(f"Retrieved {len(retrieved_docs)} documents")

    if not retrieved_docs:
        raise Exception("No documents retrieved from Qdrant.")

    user_prompt = build_user_prompt(
        user_request=user_request,
        retrieved_docs=retrieved_docs,
        email_type=email_type,
        industry=industry,
        tone=tone
    )

    if verbose:
        print("\nSending prompt to Claude...")

    # Retry logic: 3 attempts with exponential backoff
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            response = get_client().messages.create(
                model=ANTHROPIC_MODEL,
                max_tokens=1024,
                temperature=0.3,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_prompt}]
            )
            break  # success — exit retry loop
        except Exception as e:
            if attempt == max_retries:
                raise
            wait = 2 ** attempt  # 2s, 4s
            if verbose:
                print(f"API call failed (attempt {attempt}/{max_retries}): {e}. Retrying in {wait}s...")
            time.sleep(wait)

    generated_email = response.content[0].text
    return generated_email, retrieved_docs


# =====================================================
# FASTAPI APP
# =====================================================

app = FastAPI(
    title="Oppora RAG API",
    description=(
        "REST API for the Oppora AI Sales Outreach Engine. "
        "Generate production-ready cold emails and follow-ups "
        "using Retrieval-Augmented Generation (RAG) + Claude."
    ),
    version="1.0.0",
    contact={"name": "Oppora Team"},
)

# ─── Optional API Key Security ────────────────────────────────────────────────
# Set API_KEY in .env to protect your endpoints.
# If not set, the API runs open (suitable for local / dev use).

API_KEY = os.getenv("API_KEY", "")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def verify_api_key(key: str = Security(api_key_header)):
    if not API_KEY:
        return  # No key configured → open access
    if key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing API key. Pass it as the X-API-Key header."
        )


# ─── Request / Response Models ────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "query": "Cold email for a VP of Sales at a mid-size SaaS company about reducing enterprise sales cycles",
                "top_k": 3,
                "email_type": "cold_email",
                "industry": "SaaS / Tech",
                "tone": "consultative"
            }
        }
    }

    query: str
    top_k: int = 3
    email_type: Optional[str] = "Any"
    industry: Optional[str] = "Any"
    tone: Optional[str] = "Any"

class GenerateResponse(BaseModel):
    email: str
    sources: list
    sources_count: int
    model_used: str

class RetrieveRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "query": "follow up email for fintech VP",
                "top_k": 5,
                "email_type": "followup_1",
                "industry": "Fintech / Payments / Banking",
                "tone": "professional"
            }
        }
    }

    query: str
    top_k: int = 5
    email_type: Optional[str] = "Any"
    industry: Optional[str] = "Any"
    tone: Optional[str] = "Any"

class RetrieveResponse(BaseModel):
    results: list
    count: int


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/", tags=["Info"])
def root():
    """Welcome message — confirms the API is running."""
    return {
        "service": "Oppora RAG API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "model": ANTHROPIC_MODEL,
        "endpoints": {
            "POST /generate": "Generate an outreach email using RAG + Claude",
            "POST /retrieve": "Search the Qdrant vector database",
            "GET  /health":   "Health check"
        }
    }


@app.get("/health", tags=["Info"])
def health():
    """Health check — returns ok when the server is alive."""
    return {
        "status": "ok",
        "service": "Oppora RAG API",
        "version": "1.0.0",
        "model": ANTHROPIC_MODEL
    }


@app.post("/generate", response_model=GenerateResponse, tags=["RAG"])
def api_generate(req: GenerateRequest, _=Security(verify_api_key)):
    """
    **Generate a sales outreach email** using RAG + Claude.

    - Embeds your query with `e5-large-v2`
    - Retrieves the top-K semantically matched examples from Qdrant
    - Applies optional metadata filters (email_type, industry, tone)
    - Sends the retrieved context + your query to Claude to generate the email

    Returns the generated email and the source documents used.
    """
    try:
        email, sources = generate_email(
            user_request=req.query,
            top_k=req.top_k,
            email_type=req.email_type if req.email_type != "Any" else None,
            industry=req.industry if req.industry != "Any" else None,
            tone=req.tone if req.tone != "Any" else None,
            verbose=False
        )

        # Post-processing (same as Streamlit app)
        email = _capitalize_subject(email)
        email = _remove_em_dashes(email)

        return GenerateResponse(
            email=email,
            sources=sources,
            sources_count=len(sources),
            model_used=ANTHROPIC_MODEL
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.post("/retrieve", response_model=RetrieveResponse, tags=["RAG"])
def api_retrieve(req: RetrieveRequest, _=Security(verify_api_key)):
    """
    **Search the Qdrant vector database** for semantically similar email examples.

    Useful for inspecting what your RAG pipeline retrieves before generation,
    or for building your own generation logic on top of the retrieved documents.
    """
    try:
        results = retrieve(
            query=req.query,
            top_k=req.top_k,
            email_type=req.email_type if req.email_type != "Any" else None,
            industry=req.industry if req.industry != "Any" else None,
            tone=req.tone if req.tone != "Any" else None,
            verbose=False
        )
        return RetrieveResponse(results=results, count=len(results))

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# =====================================================
# POST-PROCESSING HELPERS  (shared with app.py)
# =====================================================

def _capitalize_subject(text: str) -> str:
    """Ensure the Subject line always starts with a capital letter."""
    def _cap(m):
        prefix = m.group(1)
        rest   = m.group(2)
        return prefix + rest[0].upper() + rest[1:] if rest else prefix
    return re.sub(r'(Subject:\s*)(.+)', _cap, text, count=1)

def _remove_em_dashes(text: str) -> str:
    """Replace em dashes with a comma so emails read human-written."""
    text = re.sub(r'\s*\u2014\s*', ', ', text)
    text = text.replace('\u2014', ', ')
    return text


# =====================================================
# ENTRY POINT  — python main.py  → starts API server
# =====================================================

if __name__ == "__main__":
    print("\n")
    print("=" * 60)
    print("  OPPORA RAG API  —  FastAPI + Uvicorn")
    print("=" * 60)
    print(f"  Model     : {ANTHROPIC_MODEL}")
    print(f"  API Key   : {'SET ✓' if API_KEY else 'NOT SET (open access)'}")
    print(f"  Docs      : http://localhost:8000/docs")
    print(f"  Health    : http://localhost:8000/health")
    print("=" * 60)
    print()

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )