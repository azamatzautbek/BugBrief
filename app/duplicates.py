"""Duplicate detection (stretch goal 2).

Simple TF-IDF + cosine similarity, written by hand so we do not need extra libraries.
We compare the new description with descriptions already saved in the database.
"""
import math
import re
from collections import Counter

STOPWORDS = set("""a an the and or but if of to in on at for with is are was were be been it this that
i we you my our when then after before so not no do does did can cant can't cannot have has had
from by as page app button get gets got just also very there they them its it's""".split())


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Zа-яА-ЯәіңғүұқөһӘІҢҒҮҰҚӨҺ0-9]+", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


def _tfidf(docs: list[list[str]]) -> list[dict[str, float]]:
    n = len(docs)
    df = Counter(w for d in docs for w in set(d))
    vecs = []
    for d in docs:
        tf = Counter(d)
        vecs.append({w: (c / max(len(d), 1)) * (math.log((1 + n) / (1 + df[w])) + 1) for w, c in tf.items()})
    return vecs


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    common = set(a) & set(b)
    num = sum(a[w] * b[w] for w in common)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def find_duplicates(new_text: str, existing: list[tuple[int, str, str]], threshold: float,
                    top_k: int = 3) -> list[tuple[int, str, float]]:
    """existing: list of (id, title, description). Returns (id, title, similarity) sorted desc."""
    if not existing:
        return []
    docs = [tokenize(new_text)] + [tokenize(t + " " + d) for _, t, d in existing]
    vecs = _tfidf(docs)
    scored = [(rid, title, round(_cosine(vecs[0], vecs[i + 1]), 3))
              for i, (rid, title, _) in enumerate(existing)]
    scored = [s for s in scored if s[2] >= threshold]
    return sorted(scored, key=lambda s: s[2], reverse=True)[:top_k]
