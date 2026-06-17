"""harness.py — run a model over the dataset and grade it with exact match.

This is the first vertical slice of the eval engine: one model (Claude), one grader
(exact match). The model registry and grader set grow from here (OpenAI/Gemini/Navigator
wrappers; the LLM judge and pairwise graders).

Usage:
    uv run python harness.py                 # run claude over all 20 examples
    uv run python harness.py --limit 3       # cheap smoke test on the first 3
    uv run python harness.py --model claude  # explicit model

Outputs:
    results/raw/<model>.jsonl    one line per example: excerpt id, gold, prediction, score
    results/scores/<model>.json  aggregate exact-match scores + per-difficulty breakdown
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from graders import exact_match, llm_judge
from models.navigator import NavigatorModel

ROOT = Path(__file__).parent
DATASET = ROOT / "data" / "dataset.jsonl"
RAW_DIR = ROOT / "results" / "raw"
SCORES_DIR = ROOT / "results" / "scores"

# Models reached via a direct provider SDK (need their own API key). "claude" uses the
# Anthropic SDK and is only usable with a direct Anthropic key — see models/claude.py.
SPECIAL_MODELS: dict[str, object] = {}


def build_model(model_name: str):
    """`claude` -> Anthropic SDK; anything else -> a Navigator (OpenAI-compatible) model id."""
    if model_name == "claude":
        from models.claude import ClaudeModel
        return ClaudeModel()
    return NavigatorModel(model_name)


def load_dataset() -> list[dict]:
    return [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]


def run(model_name: str, limit: int | None, judge_model: str | None) -> None:
    model = build_model(model_name)
    judge = llm_judge.LLMJudge(judge_model) if judge_model else None
    examples = load_dataset()
    if limit:
        examples = examples[:limit]

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    SCORES_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = RAW_DIR / f"{model.name}.jsonl"

    per_example = []
    judge_scores = []
    by_difficulty = defaultdict(list)
    n_errors = 0
    with raw_path.open("w", encoding="utf-8") as raw_f:
        for ex in examples:
            record = {
                "id": ex["id"], "company": ex["company"], "difficulty": ex["difficulty"],
                "gold": ex["reference"],
            }
            try:
                pred = model.extract(ex["excerpt"])
            except Exception as e:  # flaky proxy / parse failure — record and continue
                n_errors += 1
                record["error"] = f"{type(e).__name__}: {e}"
                pred = []
                print(f"  {ex['id']} [{ex['difficulty']:<6}] EXTRACT ERROR: {record['error'][:80]}")

            s = exact_match.score(ex["reference"], pred)
            per_example.append(s)
            by_difficulty[ex["difficulty"]].append(s)
            record["prediction"] = pred
            record["exact_match"] = s
            line = f"  {ex['id']} [{ex['difficulty']:<6}] f1={s['f1']:.2f}"

            if judge and "error" not in record:
                try:
                    j = judge.judge(ex["excerpt"], ex["reference"], pred)
                    judge_scores.append(j)
                    record["judge"] = j
                    line += (f"  judge(c/a/f)={j['completeness']}/{j['accuracy']}/{j['faithfulness']}"
                             f"{' [cached]' if j['cached'] else ''}")
                except Exception as e:
                    n_errors += 1
                    record["judge_error"] = f"{type(e).__name__}: {e}"
                    line += f"  JUDGE ERROR: {record['judge_error'][:60]}"
            raw_f.write(json.dumps(record, ensure_ascii=False) + "\n")
            if "error" not in record:
                print(line)

    overall = exact_match.aggregate(per_example)
    difficulty_scores = {d: exact_match.aggregate(v) for d, v in by_difficulty.items()}

    scores = {
        "model": model.name,
        "model_id": getattr(model, "model_id", None),
        "n_examples": len(examples),
        "exact_match": overall,
        "by_difficulty": difficulty_scores,
        "n_errors": n_errors,
    }
    if judge:
        scores["judge_model"] = judge.judge_model
        scores["llm_judge"] = llm_judge.aggregate(judge_scores)
    (SCORES_DIR / f"{model.name}.json").write_text(
        json.dumps(scores, indent=2), encoding="utf-8")

    print(f"\n{'=' * 50}")
    print(f"{model.name} ({model.model_id}) — {len(examples)} examples")
    print(f"  exact-match micro F1: {overall['micro_f1']:.3f}  "
          f"(P {overall['micro_precision']:.3f} / R {overall['micro_recall']:.3f})")
    print(f"  exact-match macro F1: {overall['macro_f1']:.3f}")
    for d in ("easy", "medium", "hard"):
        if d in difficulty_scores:
            print(f"    {d:<6} micro F1: {difficulty_scores[d]['micro_f1']:.3f}")
    if judge:
        j = scores["llm_judge"]
        print(f"  judge ({judge.judge_model}) means — "
              f"completeness {j['mean_completeness']:.2f} / "
              f"accuracy {j['mean_accuracy']:.2f} / "
              f"faithfulness {j['mean_faithfulness']:.2f}")
    print(f"Wrote {raw_path} and {SCORES_DIR / f'{model.name}.json'}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Run a model over the dataset and grade it.")
    ap.add_argument("--model", default="gpt-oss-120b",
                    help="'claude' (Anthropic SDK) or a Navigator model id, e.g. gpt-oss-120b, "
                         "llama-3.3-70b-instruct, gemma-3-27b-it, mistral-small-3.1")
    ap.add_argument("--limit", type=int, default=None, help="only run the first N examples")
    ap.add_argument("--judge", nargs="?", const=llm_judge.DEFAULT_JUDGE, default=None,
                    metavar="MODEL",
                    help=f"also run the LLM judge (default judge: {llm_judge.DEFAULT_JUDGE}); "
                         "pass a model id to override")
    args = ap.parse_args()
    run(args.model, args.limit, args.judge)


if __name__ == "__main__":
    main()
