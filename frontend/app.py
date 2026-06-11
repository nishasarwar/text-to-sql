"""
frontend/app.py
Streamlit UI — chat-style interface for the Text-to-SQL engine.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

# ── page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Text-to-SQL Engine",
    page_icon="🔍",
    layout="wide",
)

# ── styles ────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
  .sql-box {
    background: #1e1e2e;
    color: #cdd6f4;
    padding: 1rem 1.2rem;
    border-radius: 8px;
    font-family: 'Courier New', monospace;
    font-size: 13px;
    line-height: 1.6;
    white-space: pre-wrap;
    margin-bottom: 1rem;
  }
  .metric-card {
    background: #f8f9fa;
    border: 1px solid #e9ecef;
    border-radius: 8px;
    padding: 1rem;
    text-align: center;
  }
  .stTextInput > div > div > input {
    font-size: 15px;
  }
</style>
""", unsafe_allow_html=True)


# ── sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🔍 Text-to-SQL")
    st.caption("Natural language → SQL → results")
    st.divider()

    # health check
    try:
        r = requests.get(f"{API_URL}/health", timeout=3)
        if r.status_code == 200:
            h = r.json()
            st.success("API connected")
            st.caption(f"Model: `{h['model']}`")
        else:
            st.error("API error")
    except Exception:
        st.error("API offline — run uvicorn first")

    st.divider()
    st.subheader("Try these questions")

    try:
        ex = requests.get(f"{API_URL}/examples", timeout=3).json()["examples"]
    except Exception:
        ex = []

    for e in ex:
        if st.button(e, use_container_width=True, key=e):
            st.session_state["prefill"] = e

    st.divider()
    if st.button("🗑️ Clear history", use_container_width=True):
        st.session_state["history"] = []
        st.rerun()

    st.divider()
    st.subheader("Schema explorer")
    try:
        schema = requests.get(f"{API_URL}/schema", timeout=3).json()["tables"]
        for t in schema:
            with st.expander(f"**{t['name']}** — {t['row_count']} rows"):
                for c in t["columns"]:
                    flags = []
                    if c["primary_key"]:
                        flags.append("PK")
                    if c["foreign_key"]:
                        flags.append(f"FK→{c['foreign_key']}")
                    label = f"`{c['name']}` *{c['type']}*"
                    if flags:
                        label += f" · {', '.join(flags)}"
                    st.markdown(label)
    except Exception:
        st.caption("Schema unavailable")


# ── main area ─────────────────────────────────────────────────────────────────

st.title("Ask your database anything")
st.caption(
    "Powered by RAG + Groq Llama 3 · "
    "Schema-aware SQL generation · "
    "E-commerce demo database"
)
st.divider()

# session state
if "history" not in st.session_state:
    st.session_state["history"] = []
if "input_value" not in st.session_state:
    st.session_state["input_value"] = ""

# sidebar button clicked → prefill + immediately run
if "prefill" in st.session_state:
    prefill_q = st.session_state.pop("prefill")
    st.session_state["input_value"] = prefill_q
    st.session_state["run_now"] = prefill_q

# input
col_input, col_btn = st.columns([5, 1])
with col_input:
    question = st.text_input(
        "Your question",
        value=st.session_state["input_value"],
        placeholder="e.g. What are the top 5 products by revenue?",
        label_visibility="collapsed",
        key="question_input",
    )
with col_btn:
    run = st.button("Ask", type="primary", use_container_width=True)

# sync input back to session state
st.session_state["input_value"] = question


# ── query execution ───────────────────────────────────────────────────────────

def auto_chart(df: pd.DataFrame, question: str):
    """Try to render a sensible chart for the result."""
    if df.empty or len(df.columns) < 2:
        return

    # identify numeric cols
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()

    if not num_cols:
        return

    y_col = num_cols[0]
    q_lower = question.lower()

    # time series
    date_cols = [c for c in df.columns if "month" in c or "date" in c or "year" in c]
    if date_cols:
        fig = px.line(
            df, x=date_cols[0], y=y_col,
            title=f"{y_col} over time",
            markers=True,
            color_discrete_sequence=["#6366f1"],
        )
        st.plotly_chart(fig, use_container_width=True)
        return

    # bar chart
    if cat_cols:
        x_col = cat_cols[0]
        fig = px.bar(
            df.head(20), x=x_col, y=y_col,
            title=f"{y_col} by {x_col}",
            color=y_col,
            color_continuous_scale="Blues",
        )
        fig.update_layout(showlegend=False, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        return

    # fallback: just show the table
    st.dataframe(df, use_container_width=True)


def run_query(q: str):
    with st.spinner("Thinking..."):
        try:
            resp = requests.post(
                f"{API_URL}/query",
                json={"question": q},
                timeout=30,
            )
        except requests.exceptions.ConnectionError:
            st.error("Cannot reach API. Is uvicorn running?")
            return

    if resp.status_code == 200:
        data = resp.json()
        st.session_state["history"].insert(0, {"question": q, "data": data})
    elif resp.status_code == 422:
        detail = resp.json().get("detail", "Unknown error")
        st.session_state["history"].insert(0, {
            "question": q,
            "data": {"success": False, "error": detail},
        })
    else:
        st.error(f"API returned {resp.status_code}")


run_now = st.session_state.pop("run_now", None)
if (run and question.strip()) or run_now:
    run_query((run_now or question).strip())

# ── history display ───────────────────────────────────────────────────────────

for i, item in enumerate(st.session_state["history"]):
    q = item["question"]
    d = item["data"]

    with st.container():
        st.markdown(f"### 💬 {q}")

        if not d.get("success", True) or "error" in d and d["error"]:
            st.error(d.get("error", "Something went wrong."))
        else:
            tab_results, tab_sql, tab_chart = st.tabs(
                ["📊 Results", "🔧 SQL", "📈 Chart"]
            )

            df = pd.DataFrame(d["rows"], columns=d["columns"])

            with tab_results:
                st.caption(f"{d['row_count']} rows returned")
                st.dataframe(df, use_container_width=True, height=300)

            with tab_sql:
                st.markdown(
                    f'<div class="sql-box">{d["sql"]}</div>',
                    unsafe_allow_html=True,
                )
                st.download_button(
                    "⬇ Download SQL",
                    data=d["sql"],
                    file_name=f"query_{i}.sql",
                    mime="text/plain",
                    key=f"dl_{i}",
                )

            with tab_chart:
                auto_chart(df, q)

        st.divider()
