"""
sql_generator.py
LangChain + Groq chain: question → schema context → SQL → execute → results.
"""

import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import settings
from pipeline.vector_store import retrieve_relevant_schemas, build_vector_store


# ── response dataclass ────────────────────────────────────────────────────────

@dataclass
class SQLResult:
    question: str
    sql: str
    columns: list[str]
    rows: list[tuple]
    row_count: int
    error: str | None = None
    schema_context: str = ""
    df: Any = field(default=None, repr=False)   # pandas DataFrame

    @property
    def success(self) -> bool:
        return self.error is None


# ── prompt ────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert SQL analyst. Your job is to convert natural language questions into correct SQLite SQL queries.

RULES:
1. Output ONLY the raw SQL query — no markdown, no backticks, no explanation.
2. Use only the tables and columns provided in the schema context below.
3. Always use table aliases for clarity in JOINs.
4. For revenue/sales calculations use: quantity * unit_price * (1 - discount_pct / 100.0)
5. Always include LIMIT {max_rows} unless the user asks for all records.
6. Use strftime('%Y', order_date) for year filtering on dates.
7. Never use SELECT * — always name the columns explicitly.
8. If the question cannot be answered with the given schema, reply with exactly: CANNOT_ANSWER

SCHEMA CONTEXT:
{schema_context}
"""

HUMAN_PROMPT = "Question: {question}"


# ── LLM chain ─────────────────────────────────────────────────────────────────

def build_chain():
    llm = ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0,          # deterministic SQL
        max_tokens=1024,
    )
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human",  HUMAN_PROMPT),
    ])
    return prompt | llm | StrOutputParser()


_chain = None

def get_chain():
    global _chain
    if _chain is None:
        settings.validate()
        _chain = build_chain()
    return _chain


# ── SQL helpers ───────────────────────────────────────────────────────────────

def clean_sql(raw: str) -> str:
    """Strip markdown fences and whitespace the LLM sometimes adds."""
    raw = raw.strip()
    # remove ```sql ... ``` or ``` ... ```
    raw = re.sub(r"^```(?:sql)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)
    return raw.strip()


def execute_sql(sql: str) -> tuple[list[str], list[tuple]]:
    """Run SQL against the SQLite database and return (columns, rows)."""
    conn = sqlite3.connect(settings.DB_PATH)
    try:
        cur = conn.execute(sql)
        columns = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(settings.MAX_ROWS_RETURNED)
        return columns, rows
    finally:
        conn.close()


# ── main entry point ──────────────────────────────────────────────────────────

def answer_question(question: str) -> SQLResult:
    """
    Full pipeline:
      1. Retrieve relevant schema chunks from ChromaDB
      2. Call Groq LLM to generate SQL
      3. Execute SQL on SQLite
      4. Return structured result
    """
    print(f"\n▶ Question: {question}")

    # 1. schema retrieval
    schema_context = retrieve_relevant_schemas(question)

    # 2. SQL generation
    chain = get_chain()
    raw_sql = chain.invoke({
        "schema_context": schema_context,
        "question": question,
        "max_rows": settings.MAX_ROWS_RETURNED,
    })

    sql = clean_sql(raw_sql)
    print(f"  Generated SQL:\n{sql}\n")

    if sql.upper().startswith("CANNOT_ANSWER"):
        return SQLResult(
            question=question,
            sql=sql,
            columns=[],
            rows=[],
            row_count=0,
            error="This question cannot be answered with the available schema.",
            schema_context=schema_context,
        )

    # 3. execute
    try:
        columns, rows = execute_sql(sql)
        df = pd.DataFrame(rows, columns=columns) if columns else pd.DataFrame()
        print(f"  ✓ {len(rows)} rows returned")
        return SQLResult(
            question=question,
            sql=sql,
            columns=columns,
            rows=rows,
            row_count=len(rows),
            schema_context=schema_context,
            df=df,
        )
    except Exception as e:
        print(f"  ✗ SQL error: {e}")
        return SQLResult(
            question=question,
            sql=sql,
            columns=[],
            rows=[],
            row_count=0,
            error=str(e),
            schema_context=schema_context,
        )


# ── smoke test ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    build_vector_store()   # no-op if already built

    test_questions = [
        "Who are the top 5 customers by total revenue?",
        "What is the monthly revenue trend for the last 6 months?",
        "Which product category has the highest average order value?",
        "How many orders did each sales rep close, and what was their total revenue?",
    ]

    for q in test_questions:
        result = answer_question(q)
        if result.success:
            print(result.df.to_string(index=False))
        else:
            print(f"  Error: {result.error}")
        print("-" * 60)
