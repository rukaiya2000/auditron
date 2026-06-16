# Auditron — Domain-Specific LLM Eval Suite (Financial 10-K Extraction)

An eval that measures whether frontier LLMs can reliably extract structured
financial data — `(metric, value, period)` triples — from real SEC 10-K filings,
graded three independent ways to surface where each grader fails.

**Task:** given a 200–800 word 10-K excerpt, extract every `(metric, value, period)`
triple as a JSON array, where:
- **metric** — canonical line item (e.g. `Total net revenue`, `Provision for income taxes`)
- **value** — numeric value with units (e.g. `$182,447 million`, `15.6%`)
- **period** — fiscal period (e.g. `FY2025`)

The deeper goal is to internalize the **construct-validity problem**: the gap between
what an eval *measures* and what you actually *care about* (a wrong number is worse
than no number, and models hallucinate plausible figures).

> Status: **dataset complete and verified.** Harness, graders, model wrappers, and
> results are not yet built (see [Roadmap](#roadmap)). This README documents the
> dataset and the intended pipeline; it will be updated with findings after the first run.

---

## Dataset

`data/dataset.jsonl` — 20 hand-labeled examples, one JSON object per line.

| Property | Value |
|---|---|
| Examples | 20 |
| Industries | tech, retail, finance, energy, healthcare (4 each) |
| Difficulty | 8 easy / 8 medium / 4 hard |
| Gold triples | 204, all verified verbatim against `data/raw/` |
| Excerpt length | 204–272 words (PRD floor: 200) |
| Companies | Apple, Walmart, JPMorgan Chase, Exxon Mobil, Johnson & Johnson (FY2025; Walmart FY2026) |

Difficulty reflects *extraction* difficulty, not just length:
- **easy** — a few clearly-stated triples, unambiguous periods (3–4 triples)
- **medium** — a full small table or mixed prose/table (8–12 triples)
- **hard** — dense multi-period tables with footnotes, negatives, and GAAP vs.
  non-GAAP distinctions (18–36 triples; e.g. the JPMorgan revenue table = 36)

### Record schema

```json
{
  "id": "ex020",
  "company": "JPMorgan Chase & Co.",
  "industry": "finance",
  "source": "JPMorgan Chase & Co., FY2025 Form 10-K filed 2026-02-13, Item 7 (MD&A)",
  "difficulty": "hard",
  "excerpt": "... 200-800 words of real 10-K MD&A text ...",
  "reference": [
    {"metric": "Total net revenue", "value": "$182,447 million", "period": "FY2025"}
  ],
  "notes": "236 words; 36 reference triples. JPMorgan FY2025 10-K, Revenue table ..."
}
```

### Why hand-labeled (and why not auto-extracted)

The reference triples *are* the eval's measurement instrument — if they are wrong,
the eval measures nothing. Modern 10-Ks are inline-XBRL: numbers are fragmented
across individual lines, so naive auto-extraction yields garbage (footnote markers
parsed as metrics, fiscal years parsed as values, empty references on prose). Every
value in `data/dataset.jsonl` was therefore read from the source filing and checked
by hand. Labels are encoded in `build_dataset.py` so they are reviewable and the
dataset is reproducible.

### Why 20 (not 100)

Small by design: the point is eval *methodology*, not a statistically rigorous
benchmark. With n=20, confidence intervals are wide and small model differences
won't be distinguishable — **rank order matters more than absolute scores.** The
pipeline scales to 100+ unchanged if more rigor is wanted later.

---

## Repository layout

```
auditron/
├── README.md
├── pyproject.toml / uv.lock      # deps: requests, beautifulsoup4
├── build_dataset.py              # source of truth → regenerates data/dataset.jsonl
├── fetch_data.py                 # EDGAR fetcher → data/raw/ only (fetch-only)
└── data/
    ├── dataset.jsonl             # 20 labeled examples  ✅
    ├── raw/                      # source 10-K excerpts, one .txt per company (audit trail)
    └── cache/                    # local judge cache (gitignored)
```

> **Separation of concerns:** `fetch_data.py` only fetches raw 10-K prose into
> `data/raw/`. `build_dataset.py` is the single source of truth for
> `data/dataset.jsonl` — its (metric, value, period) triples are hand-verified,
> because the gold labels *are* the eval's measurement instrument and cannot be
> reliably auto-extracted from inline-XBRL.

---

## Setup & reproduction

Requires [uv](https://docs.astral.sh/uv/) and Python 3.13.

```bash
uv sync                          # install dependencies
uv run python build_dataset.py   # (re)generate data/dataset.jsonl from hand-verified labels
```

Expected output:

```
Wrote 20 examples to .../data/dataset.jsonl
Difficulty: {'easy': 8, 'medium': 8, 'hard': 4}
Per company: {'Apple Inc.': 4, 'Walmart Inc.': 4, 'Johnson & Johnson': 4, 'Exxon Mobil Corp.': 4, 'JPMorgan Chase & Co.': 4}
Word counts: min=204, max=272, mean=234
Total reference triples: 204
```

To re-fetch the raw source filings from EDGAR (regenerates `data/raw/`):

```bash
uv run python fetch_data.py      # fetch-only: writes data/raw/, never touches dataset.jsonl
```

---

## Grading methods (planned)

Three independent graders, run over the same model outputs:

1. **Exact match** — triple-level precision/recall/F1 after canonicalization
   (lowercase, strip units, normalize period format). Strict baseline.
2. **LLM judge (Claude Haiku)** — rubric scoring: completeness, accuracy, and
   faithfulness (hallucination penalty), each 1–5, with chain-of-thought.
3. **Pairwise comparison** — top 2 models by rubric score, side-by-side, with
   randomized position to detect position bias (1 pair × 20 = 20 comparisons).

**Models under test:** Claude Sonnet, GPT-4o/5, Gemini 2.5 Pro, gpt-oss-120b
(via Navigator). Same prompt template, temperature 0.

**Caching:** Anthropic prompt caching on the static prefix for Claude calls;
local SQLite cache for judge calls keyed on `(judge_model, prompt_hash)`. Test-model
responses are deliberately *not* cached, to keep cost and non-determinism visible.

---

## Roadmap

- [x] Curate + hand-label 20 examples (`data/dataset.jsonl`)
- [ ] `harness.py` — load dataset, call models, run graders (~200 LOC, no framework)
- [ ] `graders/` — `exact_match.py`, `llm_judge.py`, `pairwise.py`
- [ ] `models/` — thin per-provider wrappers (`claude.py`, `openai_model.py`, `gemini.py`, `navigator.py`)
- [ ] `prompts/` — `extraction.txt`, `judge_rubric.txt`
- [ ] `results/` — raw outputs + scores per model per grader
- [ ] `analyze.ipynb` — disagreement analysis, position-bias check, variance check, confidence intervals
- [ ] Writeup: which model wins, which grader to trust, construct-validity issues found

---

## Source data

All filings are from [SEC EDGAR](https://www.sec.gov/edgar) (free, public). Excerpts
are drawn from Item 7 (Management's Discussion and Analysis) of each company's most
recent Form 10-K. `data/raw/` keeps the original source text so every label is
auditable against its filing.
