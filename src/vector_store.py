"""FAISS vector index for fast cosine-similarity semantic search."""

from dataclasses import dataclass
import faiss
import numpy as np

from src.chunker import TextChunk


@dataclass(frozen=True)
class SearchResult:
    """A retrieved TextChunk paired with its cosine similarity score."""

    chunk: TextChunk
    score: float


class FAISSStore:
    """In-memory FAISS IndexFlatIP store for normalized embeddings."""

    def __init__(self) -> None:
        self._index: faiss.IndexFlatIP | None = None
        self._chunks: list[TextChunk] = []

    @property
    def size(self) -> int:
        """Number of indexed chunks."""
        return len(self._chunks)

    def build(self, chunks: list[TextChunk], embeddings: np.ndarray) -> None:
        """Build a fresh FAISS index from chunks and their normalized embeddings.

        Raises:
            ValueError: If chunks and embeddings are empty or mismatched.
        """
        if not chunks:
            raise ValueError("Cannot build index from empty chunks.")
        if embeddings.ndim != 2 or embeddings.shape[0] != len(chunks):
            raise ValueError(
                f"Embeddings shape {embeddings.shape} does not match "
                f"{len(chunks)} chunks."
            )

        vectors = np.ascontiguousarray(embeddings, dtype=np.float32)
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(vectors)

        self._index = index
        self._chunks = list(chunks)

    def search(self, query_embedding: np.ndarray, top_k: int = 4) -> list[SearchResult]:
        """Return the top_k most similar chunks for a normalized query vector."""
        if self._index is None or not self._chunks:
            raise ValueError("FAISS index has not been built yet.")
        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")

        k = min(top_k, len(self._chunks))
        query_vec = np.ascontiguousarray(query_embedding, dtype=np.float32)
        if query_vec.ndim == 1:
            query_vec = query_vec.reshape(1, -1)

        scores, indices = self._index.search(query_vec, k)
        results: list[SearchResult] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            results.append(SearchResult(chunk=self._chunks[idx], score=float(score)))
        return results
