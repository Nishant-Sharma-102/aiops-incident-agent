"""Lightweight RAG over the runbook knowledge base.

Retrieval is TF-IDF + cosine similarity in pure Python, so the project has no
heavy dependencies and is fully testable offline. The `Retriever` interface is
deliberately tiny: swap in embeddings + a vector DB (pgvector, Chroma, ...) by
reimplementing `search`.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

STOP = set("a an the and or of to in on for is are was were be by with at as it this that from into".split())


def _tok(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP and len(t) > 1]


@dataclass
class Doc:
    id: str
    title: str
    action: str
    body: str
    tokens: list[str]


@dataclass
class Hit:
    id: str
    title: str
    action: str
    score: float
    snippet: str


def _parse(path: Path) -> Doc:
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    if raw.startswith("---"):
        _, fm, body = raw.split("---", 2)
        for line in fm.strip().splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
    title = meta.get("title", path.stem)
    # title and symptoms are weighted by repetition
    text = f"{title} {title} {meta.get('symptoms', '')} {meta.get('symptoms', '')} {body}"
    return Doc(path.stem, title, meta.get("action", "none"), body.strip(), _tok(text))


class Retriever:
    def __init__(self, runbook_dir: str | Path):
        self.docs = [_parse(p) for p in sorted(Path(runbook_dir).glob("*.md"))]
        n = len(self.docs)
        df = Counter(t for d in self.docs for t in set(d.tokens))
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vecs = [self._vec(d.tokens) for d in self.docs]

    def _vec(self, tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        v = {t: (1 + math.log(c)) * self.idf.get(t, 0.0) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def search(self, query: str, k: int = 3) -> list[Hit]:
        q = self._vec(_tok(query))
        scored = [(sum(w * dv.get(t, 0.0) for t, w in q.items()), d) for d, dv in zip(self.docs, self.vecs)]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [Hit(d.id, d.title, d.action, round(s, 3), d.body[:280].replace("\n", " "))
                for s, d in scored[:k] if s > 0]
