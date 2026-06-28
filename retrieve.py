from sentence_transformers import SentenceTransformer

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

from config import (
    QDRANT_PATH,
    COLLECTION_NAME,
    EMBEDDING_MODEL
)


# =====================================================
# LOAD EMBEDDING MODEL (LAZY SINGLETON)
# =====================================================

_embedder = None

def get_embedder(verbose: bool = True):
    """Lazy-load the embedding model once per process. Safe to call repeatedly."""
    global _embedder
    if _embedder is None:
        if verbose:
            print(f"\nLoading Embedding Model: {EMBEDDING_MODEL}")
        _embedder = SentenceTransformer(EMBEDDING_MODEL)
        if verbose:
            print("Embedding Model Loaded")
    return _embedder


# =====================================================
# QDRANT CLIENT (LAZY SINGLETON)
# =====================================================

_qdrant_client = None

def get_qdrant_client():
    """Return a shared Qdrant client, creating it once per process."""
    global _qdrant_client
    if _qdrant_client is None:
        _qdrant_client = QdrantClient(path=QDRANT_PATH)
    return _qdrant_client





# =====================================================
# RETRIEVE FUNCTION
# =====================================================

def retrieve(
    query: str,
    top_k: int = 5,
    email_type: str = None,
    industry: str = None,
    tone: str = None,
    verbose: bool = True
):
    embedder = get_embedder(verbose=verbose)
    query_embedding = embedder.encode(
        f"query: {query}",
        normalize_embeddings=True
    ).tolist()

    # Construct the metadata filters
    filter_conditions = []
    if email_type and email_type != "Any":
        filter_conditions.append(
            FieldCondition(
                key="email_type",
                match=MatchValue(value=email_type)
            )
        )
    if industry and industry != "Any":
        filter_conditions.append(
            FieldCondition(
                key="industry",
                match=MatchValue(value=industry)
            )
        )
    if tone and tone != "Any":
        filter_conditions.append(
            FieldCondition(
                key="tone",
                match=MatchValue(value=tone)
            )
        )

    query_filter = Filter(must=filter_conditions) if filter_conditions else None

    client = get_qdrant_client()
    results = client.search(
        collection_name=COLLECTION_NAME,
        query_vector=query_embedding,
        query_filter=query_filter,
        limit=top_k
    )

    retrieved = []

    for hit in results:

        payload = hit.payload

        retrieved.append({

            "score":
                round(hit.score, 4),

            "industry":
                payload.get(
                    "industry",
                    ""
                ),

            "seniority":
                payload.get(
                    "seniority",
                    ""
                ),

            "email_type":
                payload.get(
                    "email_type",
                    ""
                ),

            "tone":
                payload.get(
                    "tone",
                    ""
                ),

            "subject":
                payload.get(
                    "subject",
                    ""
                ),

            "body":
                payload.get(
                    "body",
                    ""
                ),

            "document":
                payload.get(
                    "document",
                    ""
                )
        })

    return retrieved



# =====================================================
# DISPLAY RESULTS
# =====================================================

def print_results(results):

    print("\n")

    print("=" * 80)
    print("TOP RETRIEVAL RESULTS")
    print("=" * 80)

    for idx, item in enumerate(
        results,
        start=1
    ):

        print(f"\nResult #{idx}")

        print(
            f"Score: {item['score']}"
        )

        print(
            f"Industry: {item['industry']}"
        )

        print(
            f"Seniority: {item['seniority']}"
        )

        print(
            f"Type: {item['email_type']}"
        )

        print(
            f"Tone: {item['tone']}"
        )

        print(
            f"\nSubject:\n{item['subject']}"
        )

        print(
            f"\nBody:\n{item['body']}"
        )

        print("\n" + "-" * 80)


# =====================================================
# MAIN
# =====================================================

if __name__ == "__main__":

    while True:

        query = input(
            "\nEnter Query (or 'exit'): "
        )

        if query.lower() == "exit":
            break

        results = retrieve(
            query=query,
            top_k=5
        )

        print_results(
            results
        )