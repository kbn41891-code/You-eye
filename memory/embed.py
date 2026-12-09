"""Text embedders for semantic memory.

LocalEmbedder runs a free open-weight embedding model (default Qwen3-Embedding-0.6B, GGUF) on
this machine through llama.cpp: no account, no cost, works offline, project text never leaves
the machine (spec 02 §14).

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


def default_embedder() -> Embedder | None:
    """The local embedder if its runtime and model are present, else None (keyword-only)."""
    try:
        return LocalEmbedder()
    except (ImportError, FileNotFoundError):
        return None
