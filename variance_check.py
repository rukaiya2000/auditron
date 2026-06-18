"""variance_check.py — is the eval reproducible? Run the dataset twice (or more)
and measure how much a model's output drifts between identical runs.

Even at temperature 0, served LLMs are not bit-for-bit deterministic — batching,
GPU floating-point non-determinism, and MoE expert routing all inject noise. This
quantifies that: if two identical runs disagree, the eval's per-example scores
carry run-to-run noise that small model gaps can hide inside, so a leaderboard
margin smaller than this noise floor isn't real.

Test-model extractions are deliberately *not* cached, so every run here is a fresh
API call. Runs are compared pairwise (all C(n,2) pairs) on the canonicalized
triple sets, using the same canonicalization as the exact-match grader:
  - identical@triples : fraction of examples whose canonical triple multiset is
                        bit-identical across a run pair
  - self-Jaccard      : mean multiset Jaccard overlap across run pairs (1.0 = stable)
  - F1 spread         : per-run exact-match micro-F1 vs gold; max-min is the score
                        noise the leaderboard inherits from non-determinism

Usage:
    uv run python variance_check.py                          # gpt-oss-120b, 2 runs, all 20
    uv run python variance_check.py --model mistral-small-3.1 --runs 2
    uv run python variance_check.py --runs 3 --limit 5       # cheaper smoke test

Output:
    results/variance/<model>.json
"""

import argparse
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from graders import exact_match
from harness import build_model, load_dataset

ROOT = Path(__file__).parent
VAR_DIR = ROOT / "results" / "variance"


def _multiset(triples: list[dict]) -> Counter:
    return Counter(exact_match.canonicalize(t) for t in triples)


def _jaccard(a: Counter, b: Counter) -> float:
    inter = sum((a & b).values())
    union = sum((a | b).values())
    return inter / union if union else 1.0  # two empty extractions are identical


def run(model_name: str, n_runs: int, limit: int | None) -> None:
    if n_runs < 2:
        raise SystemExit("--runs must be >= 2 to measure variance")
    model = build_model(model_name)
    examples = load_dataset()
    if limit:
        examples = examples[:limit]

    # runs[r][i] = list of triples for example i on run r
    runs: list[list[list[dict]]] = []
    for r in range(n_runs):
        print(f"\n--- run {r + 1}/{n_runs} ---")
        preds = []
        for ex in examples:
            try:
                pred = model.extract(ex["excerpt"])
            except Exception as e:  # flaky proxy — record empty, keep going
                pred = []
                print(f"  {ex['id']} EXTRACT ERROR: {type(e).__name__}: {e}")
            preds.append(pred)
            print(f"  {ex['id']} [{ex['difficulty']:<6}] {len(pred)} triples")
        runs.append(preds)

    # Per-run micro-F1 vs gold (does the score itself move between runs?)
    per_run_f1 = []
    for r in range(n_runs):
        scored = [exact_match.score(ex["reference"], runs[r][i])
                  for i, ex in enumerate(examples)]
        per_run_f1.append(exact_match.aggregate(scored)["micro_f1"])

    # Pairwise self-consistency across run pairs, per example
    per_example = []
    all_jaccards = []
    all_identical = []
    for i, ex in enumerate(examples):
        sets = [_multiset(runs[r][i]) for r in range(n_runs)]
        pair_jac = [_jaccard(a, b) for a, b in combinations(sets, 2)]
        pair_id = [a == b for a, b in combinations(sets, 2)]
        ex_jac = sum(pair_jac) / len(pair_jac)
        ex_id = all(pair_id)  # identical across every pair => fully stable
        per_example.append({
            "id": ex["id"], "difficulty": ex["difficulty"],
            "n_triples_per_run": [len(runs[r][i]) for r in range(n_runs)],
            "mean_pair_jaccard": ex_jac, "identical": ex_id,
        })
        all_jaccards.extend(pair_jac)
        all_identical.extend(pair_id)

    summary = {
        "model": model.name,
        "model_id": getattr(model, "model_id", None),
        "n_runs": n_runs,
        "n_examples": len(examples),
        "frac_identical": sum(all_identical) / len(all_identical) if all_identical else 1.0,
        "mean_self_jaccard": sum(all_jaccards) / len(all_jaccards) if all_jaccards else 1.0,
        "min_self_jaccard": min(all_jaccards) if all_jaccards else 1.0,
        "per_run_micro_f1": per_run_f1,
        "f1_spread": max(per_run_f1) - min(per_run_f1),
        "per_example": per_example,
    }

    VAR_DIR.mkdir(parents=True, exist_ok=True)
    out = VAR_DIR / f"{model.name}.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"\n{'=' * 50}")
    print(f"variance check — {model.name} ({model.model_id}), "
          f"{n_runs} runs x {len(examples)} examples")
    print(f"  identical triple set: {summary['frac_identical'] * 100:.0f}% of examples")
    print(f"  mean self-Jaccard:    {summary['mean_self_jaccard']:.3f} "
          f"(min {summary['min_self_jaccard']:.3f})")
    print(f"  per-run micro F1:     "
          + ", ".join(f"{f:.3f}" for f in per_run_f1)
          + f"  (spread {summary['f1_spread']:.3f})")
    print(f"Wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Measure run-to-run output variance for one model.")
    ap.add_argument("--model", default="gpt-oss-120b",
                    help="'claude' or a Navigator model id (default: gpt-oss-120b)")
    ap.add_argument("--runs", type=int, default=2, help="number of identical runs (>=2)")
    ap.add_argument("--limit", type=int, default=None, help="only run the first N examples")
    args = ap.parse_args()
    run(args.model, args.runs, args.limit)


if __name__ == "__main__":
    main()
