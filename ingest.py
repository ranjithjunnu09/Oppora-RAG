import json

from tqdm import tqdm
from sentence_transformers import SentenceTransformer

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct
)

from config import (
    QDRANT_PATH,
    COLLECTION_NAME,
    EMBEDDING_MODEL,
    DATASET_PATH
)
from retrieve import get_qdrant_client


# ==========================================================
# LOAD DATASET
# ==========================================================

def load_dataset():

    records = []

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8"
    ) as f:

        for line in f:

            line = line.strip()

            if not line:
                continue

            records.append(
                json.loads(line)
            )

    return records


# ==========================================================
# BUILD DOCUMENT
# ==========================================================

def build_document(record):

    fields = [

        "industry",
        "seniority",

        "email_type",

        "tone",
        "opening_style",
        "cta_style",

        "angle",
        "trigger",

        "offer_summary",

        "proof",
        "metric",

        "company_size",

        "subject",
        "body"
    ]

    parts = []

    for field in fields:

        value = record.get(field)

        if value:

            parts.append(
                f"{field}: {value}"
            )

    return "\n".join(parts)


# ==========================================================
# BUILD PAYLOAD
# ==========================================================

def build_payload(record):

    document = build_document(record)

    return {

        # ----------------------------------
        # IDs
        # ----------------------------------

        "source_id":
            str(record.get("id", "")),

        # ----------------------------------
        # Metadata
        # ----------------------------------

        "industry":
            str(record.get("industry", "")),

        "seniority":
            str(record.get("seniority", "")),

        "email_type":
            str(record.get("email_type", "")),

        "tone":
            str(record.get("tone", "")),

        "opening_style":
            str(record.get(
                "opening_style",
                ""
            )),

        "cta_style":
            str(record.get(
                "cta_style",
                ""
            )),

        "angle":
            str(record.get(
                "angle",
                ""
            )),

        "trigger":
            str(record.get(
                "trigger",
                ""
            )),

        "company_size":
            str(record.get(
                "company_size",
                ""
            )),

        # ----------------------------------
        # Retrieval Content
        # ----------------------------------

        "subject":
            str(record.get(
                "subject",
                ""
            )),

        "body":
            str(record.get(
                "body",
                ""
            )),

        "offer_summary":
            str(record.get(
                "offer_summary",
                ""
            )),

        "proof":
            str(record.get(
                "proof",
                ""
            )),

        "metric":
            str(record.get(
                "metric",
                ""
            )),

        # ----------------------------------
        # Full Context
        # ----------------------------------

        "document":
            document
    }


# ==========================================================
# CREATE COLLECTION
# ==========================================================

def create_collection_if_needed(
    client,
    vector_size
):

    collections = [
        c.name
        for c in client.get_collections().collections
    ]

    if COLLECTION_NAME not in collections:

        print(
            f"\nCreating Collection: {COLLECTION_NAME}"
        )

        client.create_collection(

            collection_name=COLLECTION_NAME,

            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE
            )
        )

    else:

        print(
            f"\nUsing Existing Collection: {COLLECTION_NAME}"
        )


# ==========================================================
# INGEST
# ==========================================================

def ingest():

    print(
        f"\nLoading Embedding Model: {EMBEDDING_MODEL}"
    )

    embedder = SentenceTransformer(
        EMBEDDING_MODEL
    )

    vector_size = (
        embedder.get_sentence_embedding_dimension()
    )

    print(
        f"Embedding Dimension: {vector_size}"
    )

    client = get_qdrant_client()

    try:

        create_collection_if_needed(
            client,
            vector_size
        )

        # --------------------------------------------------
        # DEDUPLICATION: collect already-indexed source_ids
        # --------------------------------------------------
        existing_ids: set[str] = set()
        offset = None
        while True:
            scroll_result, offset = client.scroll(
                collection_name=COLLECTION_NAME,
                with_payload=["source_id"],
                with_vectors=False,
                limit=256,
                offset=offset
            )
            for point in scroll_result:
                sid = (point.payload or {}).get("source_id")
                if sid:
                    existing_ids.add(sid)
            if offset is None:
                break

        if existing_ids:
            print(
                f"\nSkipping {len(existing_ids)} already-indexed records (dedup)"
            )

        records = load_dataset()

        print(
            f"\nLoaded {len(records)} records"
        )

        points = []

        batch_size = 50

        for idx, record in enumerate(
            tqdm(records)
        ):

            # Skip records already in the index
            record_sid = str(record.get("id", ""))
            if record_sid in existing_ids:
                continue

            document = build_document(
                record
            )

            embedding = embedder.encode(
                f"passage: {document}",
                normalize_embeddings=True
            ).tolist()

            payload = build_payload(
                record
            )

            points.append(

                PointStruct(

                    id=idx + 1,

                    vector=embedding,

                    payload=payload

                )

            )

            if len(points) >= batch_size:

                client.upsert(
                    collection_name=COLLECTION_NAME,
                    points=points
                )

                points = []

        if points:

            client.upsert(
                collection_name=COLLECTION_NAME,
                points=points
            )

        total = client.count(
            collection_name=COLLECTION_NAME,
            exact=True
        ).count

        print("\n==========================")
        print(
            f"Indexed Records: {total}"
        )
        print("==========================")

    finally:

        client.close()


# ==========================================================
# MAIN
# ==========================================================

if __name__ == "__main__":

    ingest()