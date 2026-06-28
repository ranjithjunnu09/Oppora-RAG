from dotenv import load_dotenv
import os

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not ANTHROPIC_API_KEY:
    print("Warning: ANTHROPIC_API_KEY is not set in environment variables or .env file.")

ANTHROPIC_MODEL = os.getenv(
    "ANTHROPIC_MODEL",
    "claude-sonnet-4-6"
)

QDRANT_PATH = os.getenv(
    "QDRANT_PATH",
    "./qdrant_db"
)

COLLECTION_NAME = os.getenv(
    "COLLECTION_NAME",
    "oppora_email_knowledge"
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "intfloat/e5-large-v2"
)

DATASET_PATH = os.getenv(
    "DATASET_PATH",
    "./data/oppora_email_dataset_560.jsonl"
)