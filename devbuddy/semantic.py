import os
import numpy as np

from openai import OpenAI

from .config import API_KEY, BASE_URL
from .cache import CACHE, digest


EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "amazon.titan-embed-text-v2:0"
)

EMBEDDING_API_URL = os.getenv(
    "EMBEDDING_API_URL",
    BASE_URL
)

EMBEDDING_CACHE_TTL = int(
    os.getenv("EMBEDDING_CACHE_TTL", "604800")
)

SEMANTIC_THRESHOLD = float(
    os.getenv("SEMANTIC_THRESHOLD", "0.95")
)


def get_embedding(text):
    """
    Generate an embedding using the Capgemini gateway.

    Embeddings are cached locally using DiskCache.
    """

    key = "embedding:" + digest({
        "model": EMBEDDING_MODEL,
        "endpoint": EMBEDDING_API_URL,
        "text": text
    })

    cached_embedding = CACHE.get(key)

    if cached_embedding is not None:
        return cached_embedding

    client = OpenAI(
        api_key=API_KEY,
        base_url=EMBEDDING_API_URL,
        timeout=45,
        max_retries=1
    )

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text
    )

    embedding = response.data[0].embedding

    CACHE.set(
        key,
        embedding,
        expire=EMBEDDING_CACHE_TTL
    )

    return embedding


def cosine_similarity(a, b):
    """
    Calculate cosine similarity between two embeddings.
    """

    vector_a = np.asarray(a, dtype=np.float32)
    vector_b = np.asarray(b, dtype=np.float32)

    denominator = (
        np.linalg.norm(vector_a)
        * np.linalg.norm(vector_b)
    )

    if denominator == 0:
        return 0.0

    return float(
        np.dot(vector_a, vector_b) / denominator
    )


def lookup(scope, question):
    """
    Search for semantically similar cached questions.
    """

    key = "semantic:" + digest(scope)

    entries = CACHE.get(key, [])

    if not entries:
        return None

    question_embedding = get_embedding(question)

    for entry in entries[-100:]:

        similarity = cosine_similarity(
            question_embedding,
            entry["embedding"]
        )

        if similarity >= SEMANTIC_THRESHOLD:
            return entry["answer"]

    return None


def store(scope, question, answer):
    """
    Store a question embedding and its LLM response.
    """

    key = "semantic:" + digest(scope)

    entries = CACHE.get(key, [])

    question_embedding = get_embedding(question)

    entries.append({
        "question": question,
        "embedding": question_embedding,
        "answer": answer
    })

    CACHE.set(
        key,
        entries[-100:],
        expire=3600
    )