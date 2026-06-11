# Text-to-SQL Engine

[![Demo Video](assets/thumbnail.png)](https://youtu.be/4s1RwMC6vxQ)

Convert natural language questions into SQL queries using RAG and an LLM — no SQL knowledge required.

Ask *"Who are the top 5 customers by revenue?"* and get back the query, the results, and a chart.

---

## How it works

```
User question
     │
     ▼
Embed question ──► ChromaDB similarity search ──► Relevant schema chunks
                                                          │
                                                          ▼
                                               Groq LLM (Llama 3.3 70B)
                                               generates SQL from context
                                                          │
                                                          ▼
                                               Execute on SQLite database
                                                          │
                                                          ▼
                                               Return results + chart
```

Schema descriptions are embedded once at startup using a HuggingFace sentence transformer (`all-MiniLM-L6-v2`). At query time, only the relevant table descriptions are retrieved and injected into the prompt — keeping token usage low and accuracy high.

---

## Tech stack

| Layer | Tools |
|---|---|
| LLM | Groq API — Llama 3.3 70B |
| Orchestration | LangChain |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` |
| Vector store | ChromaDB |
| Database | SQLite |
| API | FastAPI + Pydantic |
| Frontend | Streamlit + Plotly |
| Infra | Docker + docker-compose |

---

## Project structure

```
text-to-sql/
├── api/
│   └── main.py              # FastAPI endpoints
├── pipeline/
│   ├── schema_extractor.py  # reads SQLite metadata → rich text
│   ├── vector_store.py      # embeds schema into ChromaDB
│   └── sql_generator.py     # RAG + LLM chain → SQL → results
├── frontend/
│   └── app.py               # Streamlit UI
├── data/
│   └── seed_database.py     # generates the demo SQLite database
├── config.py                # centralised settings from .env
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Demo database

Synthetic e-commerce database with 6 tables and realistic relationships:

```
customers ──< orders ──< order_items >── products >── categories
                │
            sales_reps
```

25 customers · 20 products · ~180 orders · ~570 line items

---

## Quickstart

**1. Clone and set up environment**

```bash
git clone https://github.com/your-username/text-to-sql.git
cd text-to-sql

conda create -n text-to-sql python=3.11
conda activate text-to-sql
pip install -r requirements.txt
```

**2. Configure environment**

```bash
cp .env.example .env
# Add your Groq API key → https://console.groq.com
```

**3. Seed the database**

```bash
python data/seed_database.py
```

**4. Run (two terminals)**

```bash
# Terminal 1 — API
python -m uvicorn api.main:app --reload

# Terminal 2 — Frontend
streamlit run frontend/app.py
```

Open **http://localhost:8501**

---

## Run with Docker

```bash
cp .env.example .env   # add your GROQ_API_KEY
docker-compose up --build
```

API → http://localhost:8000/docs  
Frontend → http://localhost:8501

---

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | API status + config |
| `POST` | `/query` | Natural language → SQL → results |
| `GET` | `/schema` | Full database schema metadata |
| `GET` | `/examples` | Sample questions |

**Example request:**

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the monthly revenue for the last 6 months?"}'
```

---

## Example questions

- Who are the top 5 customers by total revenue?
- What is the monthly revenue trend for the last 6 months?
- Which product category has the highest average order value?
- How many orders did each sales rep close, and what was their total revenue?
- What are the top 3 products by units sold?
- Show me all orders that were cancelled or refunded.
- What is the average discount by product category?

---

## Key design decisions

**Why RAG over full schema injection?**  
Injecting the full schema into every prompt wastes tokens and hits context limits at scale. Embedding table descriptions and retrieving only the relevant ones keeps prompts lean and generalises to large databases.

**Why ChromaDB?**  
Persistent, file-based, no infrastructure needed. The vector store builds once and survives restarts.

**Why SQLite?**  
Zero-dependency demo database. The pipeline is database-agnostic — swap the connection string in `config.py` for PostgreSQL or any SQLAlchemy-compatible database.

**Why Groq?**  
Free tier, fast inference (~200 tokens/sec), strong SQL generation from Llama 3.3 70B.

---

## Author

Nisha Sarwar · MS Data Science, Indiana University Bloomington (Fulbright Scholar)  
[LinkedIn](https://www.linkedin.com/in/nisha-sarwar/) · [GitHub](https://github.com/nishasarwar)
