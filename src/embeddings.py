"""Sentence-Transformers embedding wrapper for StudyLens."""

import numpy as np
from sentence_transformers import SentenceTransformer

DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"


class EmbeddingModel:
    """Generates L2-normalized dense embeddings for text chunks and queries."""

    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL) -> None:
        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        """Encode a list of strings into float32 L2-normalized vectors."""
        if not texts:
            return np.empty((0, 0), dtype=np.float32)

        vectors = self._model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)

    def encode_query(self, query: str) -> np.ndarray:
        """Encode a single search query into a 2D float32 vector (1, dim)."""
        if not query.strip():
            raise ValueError("Query must not be empty.")
        return self.encode([query.strip()])
