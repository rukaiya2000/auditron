"""Grader 1: exact match — triple-level precision / recall / F1 after canonicalization.

A predicted triple matches a gold triple when their canonical (metric, value, period)
forms are equal. Matching is multiset-based, so a model that emits the same triple
twice only gets credit for as many copies as the gold has.

Canonicalization is deliberately light (lowercasing, currency/sign/whitespace
normalization). Where it is too strict — e.g. "R&D" vs "research and development",
or "$60.4 billion" vs "$60,400 million" — that is a *grader failure* the eval is meant
to surface, not something to engineer away. Compare these numbers against the LLM judge
to see where exact match under-credits a correct extraction.
"""

import re
from collections import Counter

Triple = dict[str, str]


def _canon_metric(s: str) -> str:
    s = s.lower().strip()
    s = s.replace("&", " and ")
    s = re.sub(r"[,.;:()–—/]", " ", s)  # punctuation -> space
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _canon_value(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"\b(approximately|about|around)\b|~", "", s)
    negative = False
    # parenthesized figure => negative (accounting convention)
    m = re.search(r"\(([^)]*\d[^)]*)\)", s)
    if m:
        negative = True
        s = s.replace(m.group(0), m.group(1))
    s = s.replace("$", "").replace(",", "")
    s = re.sub(r"\s*%", "%", s)          # "4.3 %" -> "4.3%"
    s = re.sub(r"\s+", " ", s).strip()
    if negative and not s.startswith("-"):
        s = "-" + s
    return s


def _canon_period(s: str) -> str:
    s = s.upper().strip()
    s = re.sub(r"\([^)]*\)", "", s)       # drop "(cumulative)" etc.
    s = s.replace(" ", "")
    return s


def canonicalize(t: Triple) -> tuple[str, str, str]:
    return (_canon_metric(t["metric"]), _canon_value(t["value"]), _canon_period(t["period"]))


def score(gold: list[Triple], pred: list[Triple]) -> dict:
    """Triple-level P/R/F1 for one example, using multiset matching."""
    g = Counter(canonicalize(t) for t in gold)
    p = Counter(canonicalize(t) for t in pred)
    tp = sum((g & p).values())
    fp = sum(p.values()) - tp
    fn = sum(g.values()) - tp
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1}


def aggregate(per_example: list[dict]) -> dict:
    """Micro-average (pool TP/FP/FN) plus macro-average F1 (mean of per-example F1)."""
    tp = sum(e["tp"] for e in per_example)
    fp = sum(e["fp"] for e in per_example)
    fn = sum(e["fn"] for e in per_example)
    micro_p = tp / (tp + fp) if (tp + fp) else 0.0
    micro_r = tp / (tp + fn) if (tp + fn) else 0.0
    micro_f1 = 2 * micro_p * micro_r / (micro_p + micro_r) if (micro_p + micro_r) else 0.0
    macro_f1 = sum(e["f1"] for e in per_example) / len(per_example) if per_example else 0.0
    return {"tp": tp, "fp": fp, "fn": fn,
            "micro_precision": micro_p, "micro_recall": micro_r, "micro_f1": micro_f1,
            "macro_f1": macro_f1}
