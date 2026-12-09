"""Text embedders for semantic memory.

LocalEmbedder runs a free open-weight embedding model (default Qwen3-Embedding-0.6B, GGUF) on
this machine through llama.cpp: no account, no cost, works offline, project text never leaves
the machine (spec 02 §14).

GeminiEmbedder uses Google's free embedding API (gemini-embedding-001, verified 2026-12-09) when
no local model is present. It needs no RAM for a model, but the text is sent to Google: the same
trade the creator chose for Gemini memory. Vectors are shortened to 768 dimensions (the model is
trained for this), a quarter of the full 3072, to keep the index small.

If no embedder is available, memory still works with keyword search, and semantic retrieval
is reported as unavailable rather than faked.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

DEFAULT_MODEL = Path(os.environ.get("YOUEYE_MODELS", "/home/user/models")) / "qwen3-embedding-0.6b-q8_0.gguf"
QUERY_PREFIX = "Instruct: Given a search query, retrieve relevant passages that answer the query\nQuery: "


class Embedder:
    name = "none"
    dim = 0

    def embed(self, texts: list[str], *, query: bool = False) -> np.ndarray:
        raise NotImplementedError


def normalize(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype=np.float32)
    n = np.linalg.norm(m, axis=1, keepdims=True)
    n[n == 0] = 1
    return m / n


class LocalEmbedder(Embedder):
    def __init__(self, model_path: str | Path = DEFAULT_MODEL, n_ctx: int = 2048, threads: int | None = None):
        import llama_cpp  # local runtime; installed with `pip install llama-cpp-python`
        self.path = Path(model_path)
        if not self.path.exists():
            raise FileNotFoundError(f"embedding model not found: {self.path}")
        self.name = f"local:{self.path.name}"
        self._llm = llama_cpp.Llama(model_path=str(self.path), embedding=True, n_ctx=n_ctx, n_batch=n_ctx,
                                    n_ubatch=n_ctx, pooling_type=llama_cpp.LLAMA_POOLING_TYPE_LAST,
                                    n_threads=threads or max(1, (os.cpu_count() or 2) - 1), verbose=False)
        self.dim = len(self._llm.embed("probe"))
        self._max_chars = n_ctx * 3  # stay under the context window (about 3+ chars per token)

    def embed(self, texts, *, query=False):
        out = []
        for t in texts:
            t = (QUERY_PREFIX + t) if query else t
            out.append(self._llm.embed(t[: self._max_chars]))
        return normalize(np.array(out))


class GeminiEmbedder(Embedder):
    def __init__(self, model: str = "gemini-embedding-001", dim: int = 768, client=None, batch: int = 100):
        self.model, self.dim, self.batch = model, dim, batch
        self.name = f"gemini:{model}:{dim}"
        self._client = client

    @property
    def client(self):
        if self._client is None:
            from hive.gemini_provider import client
            self._client = client()
        return self._client

    def embed(self, texts, *, query=False):
        from google.genai import types

        from hive.gemini_provider import with_retries
        cfg = types.EmbedContentConfig(task_type="RETRIEVAL_QUERY" if query else "RETRIEVAL_DOCUMENT",
                                       output_dimensionality=self.dim)
        out = []
        for i in range(0, len(texts), self.batch):
            part = [t[:8000] or " " for t in texts[i:i + self.batch]]
            r = with_retries(lambda: self.client.models.embed_content(model=self.model, contents=part, config=cfg),
                             what="gemini embeddings")
            out += [e.values for e in r.embeddings]
        return normalize(np.array(out))


def default_embedder() -> Embedder | None:
    """The local embedder if its runtime and model are present; else Gemini's free embeddings if a
    key is set (YOUEYE_EMBEDDER=local|gemini|none overrides); else None (keyword-only)."""
    choice = os.environ.get("YOUEYE_EMBEDDER", "")
    if choice == "none":
        return None
    if choice != "gemini":
        try:
            return LocalEmbedder()
        except (ImportError, FileNotFoundError):
            if choice == "local":
                return None
    return GeminiEmbedder() if os.environ.get("GEMINI_API_KEY") else None
