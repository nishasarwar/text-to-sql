"""
api/main.py
FastAPI backend — wraps the text-to-SQL pipeline as a REST API.
"""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import settings
from pipeline.vector_store import build_vector_store
from pipeline.sql_generator import answer_question


# ── startup: build vector store once ─────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate()
    build_vector_store()          # no-op if already built
    yield


# ── app ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Text-to-SQL Engine",
    description="Natural language → SQL → results. Powered by RAG + Groq.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # open for local dev; tighten in prod
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── schemas ───────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=5,
        example="Who are the top 5 customers by total revenue?",
    )


class QueryResponse(BaseModel):
    question: str
    sql: str
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    success: bool
    error: str | None = None


class HealthResponse(BaseModel):
    status: str
    model: str
    db: str


# ── endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health():
    """Check that the API and config are alive."""
    return HealthResponse(
        status="ok",
        model=settings.GROQ_MODEL,
        db=str(settings.DB_PATH),
    )


@app.post("/query", response_model=QueryResponse, tags=["query"])
def query(req: QueryRequest):
    """
    Convert a natural language question to SQL and return the results.

    - Retrieves relevant schema context via RAG
    - Calls Groq LLM to generate SQL
    - Executes the SQL on the SQLite database
    - Returns columns, rows, and the generated SQL
    """
    result = answer_question(req.question)

    if not result.success:
        raise HTTPException(status_code=422, detail=result.error)

    return QueryResponse(
        question=result.question,
        sql=result.sql,
        columns=result.columns,
        rows=[list(row) for row in result.rows],
        row_count=result.row_count,
        success=result.success,
        error=result.error,
    )


@app.get("/schema", tags=["meta"])
def get_schema():
    """Return the full database schema as structured metadata."""
    from pipeline.schema_extractor import extract_schema
    tables = extract_schema()
    return {
        "tables": [
            {
                "name": t.name,
                "row_count": t.row_count,
                "columns": [
                    {
                        "name": c.name,
                        "type": c.dtype,
                        "primary_key": c.is_pk,
                        "foreign_key": c.foreign_key,
                        "nullable": c.nullable,
                    }
                    for c in t.columns
                ],
            }
            for t in tables
        ]
    }


@app.get("/examples", tags=["meta"])
def get_examples():
    """Return example questions users can ask."""
    return {
        "examples": [
            "Who are the top 5 customers by total revenue?",
            "What is the monthly revenue trend for the last 6 months?",
            "Which product category has the highest average order value?",
            "How many orders did each sales rep close?",
            "Which customers are in the Enterprise segment?",
            "What are the top 3 products by units sold?",
            "Show me all orders that were cancelled or refunded.",
            "What is the average discount by product category?",
        ]
    }
