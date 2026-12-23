"""Unit tests for FAISS vector store."""

import numpy as np
import pytest

from src.chunker import TextChunk
from src.vector_store import FAISSStore


def test_faiss_store_build_and_search():
    chunks = [
        TextChunk(chunk_id=0, page_number=1, text="Gradient descent optimizes loss.", word_count=4),
        TextChunk(chunk_id=1, page_number=2, text="Photosynthesis converts sunlight.", word_count=3),
    ]
    embeddings = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ],
        dtype=np.float32,
    )

    store = FAISSStore()
    store.build(chunks, embeddings)
    assert store.size == 2

    query = np.array([[0.95, 0.05, 0.0]], dtype=np.float32)
    results = store.search(query, top_k=1)

    assert len(results) == 1
    assert results[0].chunk.chunk_id == 0
    assert results[0].score > 0.9


def test_faiss_store_search_before_build_raises():
    store = FAISSStore()
    with pytest.raises(ValueError, match="not been built"):
        store.search(np.array([[1.0, 0.0]], dtype=np.float32))
