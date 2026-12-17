"""FAISS vector store for complementary semantic retrieval (never sole source of truth)."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import numpy as np

from config import EMBEDDING_MODEL_NAME, FAISS_INDEX_PATH, FAISS_META_PATH

logger = logging.getLogger(__name__)

_MODEL_CACHE: Any = None


def _get_embedding_model(model_name: str = EMBEDDING_MODEL_NAME) -> Any:
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        from sentence_transformers import SentenceTransformer
        _MODEL_CACHE = SentenceTransformer(model_name)
    return _MODEL_CACHE


class FaissVectorStore:
    def __init__(
        self,
        index_path: Path = FAISS_INDEX_PATH,
        meta_path: Path = FAISS_META_PATH,
        model_name: str = EMBEDDING_MODEL_NAME,
    ):
        self.index_path = index_path
        self.meta_path = meta_path
        self.emb_path = index_path.with_suffix(".npy")
        self.model_name = model_name
        self.index: Any = None
        self.embeddings: np.ndarray | None = None
        self.metadata: list[dict[str, Any]] = []

    def build_and_save(self, chunks: list[dict[str, Any]]) -> int:
        """Encode chunks with SentenceTransformers and persist FAISS inner-product index."""
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        if not chunks:
            self.metadata = []
            self.meta_path.write_text("[]", encoding="utf-8")
            return 0

        model = _get_embedding_model(self.model_name)
        texts = [c["text"] for c in chunks]
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        embeddings = np.asarray(embeddings, dtype=np.float32)

        self.embeddings = embeddings
        self.metadata = chunks
        np.save(str(self.emb_path), embeddings)
        self.meta_path.write_text(json.dumps(self.metadata, indent=2), encoding="utf-8")

        try:
            import faiss
            dim = embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dim)
            self.index.add(embeddings)
            faiss.write_index(self.index, str(self.index_path))
            logger.info("Built FAISS index with %d chunks (dim=%d)", len(chunks), dim)
        except Exception as exc:
            logger.warning("FAISS unavailable (%s); using numpy inner-product fallback.", exc)
            self.index = None
        return len(chunks)

    def load(self) -> bool:
        if not self.meta_path.exists():
            return False
        self.metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))
        if self.emb_path.exists():
            self.embeddings = np.load(str(self.emb_path))
        if self.index_path.exists():
            try:
                import faiss
                self.index = faiss.read_index(str(self.index_path))
                return True
            except Exception as exc:
                logger.warning("FAISS load failed (%s); using numpy fallback.", exc)
                self.index = None
        return self.embeddings is not None

    def search(self, query: str, top_k: int = 8) -> list[dict[str, Any]]:
        if self.index is None and self.embeddings is None and not self.load():
            return []
        if not self.metadata:
            return []

        model = _get_embedding_model(self.model_name)
        q_emb = model.encode([query], normalize_embeddings=True, show_progress_bar=False)
        q_emb = np.asarray(q_emb, dtype=np.float32)

        k = min(top_k, len(self.metadata))
        if self.index is not None:
            scores, indices = self.index.search(q_emb, k)
            score_list, idx_list = scores[0], indices[0]
        elif self.embeddings is not None:
            sims = (self.embeddings @ q_emb[0]).astype(np.float32)
            idx_list = np.argsort(-sims)[:k]
            score_list = sims[idx_list]
        else:
            return []

        results: list[dict[str, Any]] = []
        for score, idx in zip(score_list, idx_list):
            if idx < 0 or idx >= len(self.metadata):
                continue
            item = dict(self.metadata[int(idx)])
            item["semantic_score"] = round(float(score), 4)
            results.append(item)
        return results
