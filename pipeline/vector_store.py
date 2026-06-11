"""
vector_store.py
Embeds schema descriptions into ChromaDB using a HuggingFace sentence
transformer. At query time, retrieves the most relevant table chunks.
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_huggingface import HuggingFaceEmbeddings

from config import settings
from pipeline.schema_extractor import extract_schema, table_to_text


# ── singleton embedding model (loaded once) ───────────────────────────────────
_embedder: HuggingFaceEmbeddings | None = None

def get_embedder() -> HuggingFaceEmbeddings:
    global _embedder
    if _embedder is None:
        print(f"Loading embedding model: {settings.EMBEDDING_MODEL} ...")
        _embedder = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        print("Embedding model loaded.")
    return _embedder


# ── ChromaDB client ───────────────────────────────────────────────────────────
def get_chroma_client() -> chromadb.PersistentClient:
    settings.CHROMA_PATH.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(
        path=str(settings.CHROMA_PATH),
        settings=ChromaSettings(anonymized_telemetry=False),
    )


COLLECTION_NAME = "schema_chunks"


def build_vector_store(force_rebuild: bool = False) -> chromadb.Collection:
    """
    Embeds all table descriptions into ChromaDB.
    If the collection already exists and force_rebuild=False, skips re-embedding.
    """
    client = get_chroma_client()

    # check if already built
    existing = [c.name for c in client.list_collections()]
    if COLLECTION_NAME in existing and not force_rebuild:
        collection = client.get_collection(COLLECTION_NAME)
        if collection.count() > 0:
            print(f"✓ Schema vector store already exists ({collection.count()} chunks). Skipping rebuild.")
            return collection
        client.delete_collection(COLLECTION_NAME)

    print("Building schema vector store...")
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    embedder = get_embedder()
    tables = extract_schema()

    docs, ids, metadatas = [], [], []
    for table in tables:
        text = table_to_text(table)
        docs.append(text)
        ids.append(f"table_{table.name}")
        metadatas.append({
            "table_name": table.name,
            "row_count": table.row_count,
            "n_columns": len(table.columns),
        })

    embeddings = embedder.embed_documents(docs)

    collection.add(
        documents=docs,
        embeddings=embeddings,
        ids=ids,
        metadatas=metadatas,
    )

    print(f"✓ Embedded {len(docs)} table schemas into ChromaDB.")
    return collection


def retrieve_relevant_schemas(query: str, top_k: int | None = None) -> str:
    """
    Given a natural language query, returns the most relevant schema chunks
    as a single formatted string ready to inject into the LLM prompt.
    """
    top_k = top_k or settings.TOP_K_SCHEMAS
    client = get_chroma_client()

    try:
        collection = client.get_collection(COLLECTION_NAME)
    except Exception:
        raise RuntimeError(
            "Schema vector store not found. Run build_vector_store() first."
        )

    embedder = get_embedder()
    query_embedding = embedder.embed_query(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    chunks = results["documents"][0]
    tables_found = [m["table_name"] for m in results["metadatas"][0]]
    print(f"  Retrieved schema chunks for tables: {tables_found}")

    return "\n\n---\n\n".join(chunks)


if __name__ == "__main__":
    # quick test — build store and run a sample query
    build_vector_store(force_rebuild=True)
    print("\n--- Test retrieval ---")
    result = retrieve_relevant_schemas("total revenue by customer")
    print(result)
