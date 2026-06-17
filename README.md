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

## Grading methods

Three independent graders, run over the same model outputs:

1. **Exact match** (`graders/exact_match.py`) — triple-level precision/recall/F1 after
   canonicalization (lowercase, strip `$`/commas, parens→negative, normalize `FY<year>`).
   Strict, formatting-sensitive baseline.
2. **LLM judge** (`graders/llm_judge.py`) — rubric scoring: completeness, accuracy,
   faithfulness, each 1–5. Instructed to forgive formatting and judge substance. Verdicts
   cached in SQLite (`data/cache/judge_cache.sqlite`) keyed on `(judge_model, prompt_hash)`.
3. **Pairwise comparison** (`graders/pairwise.py`) — top 2 models head-to-head over the 20
   excerpts, slot order randomized to control position bias.

**Models under test:** open-weight models served by the UF Navigator LiteLLM proxy
(OpenAI-compatible), called with the `openai` SDK — `gpt-oss-120b`, `llama-3.1-70b-instruct`,
`gemma-3-27b-it`, `mistral-small-3.1`, and others. Same extraction prompt, temperature 0.
The original PRD's frontier models (Claude / GPT-4o / Gemini) are not served by the proxy;
`models/claude.py` is a working Anthropic-SDK wrapper kept for a direct Anthropic key.

**Judge model:** `nemotron-3-super-120b-a12b` or `llama-3.1-70b-instruct` (the PRD's Claude
Haiku isn't on the proxy). For pairwise, use a judge that is *neither* candidate, to avoid
self-preference bias.

**Caching:** local SQLite cache for judge/pairwise calls keyed on `(judge_model,
prompt_hash)`; `models/claude.py` additionally uses Anthropic prompt caching on its static
prefix. Test-model extraction responses are deliberately *not* cached.

---

## Running the eval

```bash
uv sync                                        # install dependencies

uv run python build_dataset.py                 # 1. (re)build the gold dataset

uv run python harness.py \                     # 2. run a model over all 20 examples
    --model gpt-oss-120b \                      #    'claude' or any Navigator model id
    --judge nemotron-3-super-120b-a12b          #    also run the rubric judge
#   --limit N   runs only the first N examples (cheap smoke test)

uv run python -m graders.pairwise \            # 3. pairwise on the top 2 (neutral judge)
    --a gpt-oss-120b --b llama-3.1-70b-instruct \
    --judge nemotron-3-super-120b-a12b

uv run jupyter lab analyze.ipynb               # 4. disagreement analysis
```

Per-example predictions + scores land in `results/raw/<model>.jsonl`; aggregates in
`results/scores/<model>.json`. The Navigator API key is read from `.env` (`OPENAI_API_KEY`).

### Results (20 examples, judge `nemotron-3-super-120b-a12b`)

| Model | Exact-match micro F1 | Judge overall (1–5) |
|---|---|---|
| mistral-small-3.1 | 0.581 | 4.87 |
| gpt-oss-120b | 0.047 | 4.90 |
| llama-3.1-70b-instruct | 0.064 | 4.90 |
| gemma-3-27b-it | 0.049 | 4.67 |

The two graders produce **opposite leaderboards** — exact match (formatting-sensitive)
crowns `mistral`, the judge (formatting-forgiving) crowns `gpt-oss`/`llama`. That
disagreement is the eval's whole point; `analyze.ipynb` quantifies it.

---

## Status

- [x] Curate + hand-label 20 examples (`data/dataset.jsonl`)
- [x] `harness.py` — load dataset, call models, run graders
- [x] `graders/` — `exact_match.py`, `llm_judge.py`, `pairwise.py`
- [x] `models/` — `navigator.py` (OpenAI-compatible proxy), `claude.py` (Anthropic SDK, dormant)
- [x] `prompts/` — `extraction.txt`, `judge_rubric.txt`, `pairwise_rubric.txt`
- [x] `results/` — raw outputs + scores per model
- [x] `analyze.ipynb` — disagreement analysis

**Deviations from the original PRD:** the Navigator proxy serves open-weight models only
(no Claude / GPT-4o / Gemini), so this is an open-model comparison; the judge is an open
model (`nemotron` / `llama`) rather than Claude Haiku.
- [ ] Writeup: which model wins, which grader to trust, construct-validity issues found

---

## Source data

All filings are from [SEC EDGAR](https://www.sec.gov/edgar) (free, public). Excerpts
are drawn from Item 7 (Management's Discussion and Analysis) of each company's most
recent Form 10-K. `data/raw/` keeps the original source text so every label is
auditable against its filing.
