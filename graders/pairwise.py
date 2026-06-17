"""Grader 3: pairwise comparison — two models' extractions judged head-to-head.

The PRD's third grader: take two models (intended: the top 2 by rubric score) and, for
each of the 20 excerpts, ask a judge which extraction is better. To control position
bias, the two extractions are assigned to slots 1/2 in a seeded-random order per example
and the verdict is mapped back to the real model afterward.

Inputs are the predictions already written by harness.py to results/raw/<model>.jsonl,
joined with the excerpts in data/dataset.jsonl. Verdicts are cached in the shared SQLite
DB (table pairwise_cache) keyed on (judge_model, prompt_hash).

Run:
    uv run python -m graders.pairwise --a gpt-oss-120b --b llama-3.1-70b-instruct
"""

import argparse
import hashlib
import json
import random
import re
import sqlite3
from collections import Counter
from pathlib import Path

import openai

from graders.llm_judge import DEFAULT_JUDGE
from models.navigator import BASE_URL, _load_api_key

ROOT = Path(__file__).parent.parent
DATASET = ROOT / "data" / "dataset.jsonl"
RAW_DIR = ROOT / "results" / "raw"
SCORES_DIR = ROOT / "results" / "scores"
RUBRIC_PATH = ROOT / "prompts" / "pairwise_rubric.txt"
CACHE_PATH = ROOT / "data" / "cache" / "judge_cache.sqlite"

Triple = dict[str, str]


def _parse_winner(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            raise ValueError(f"Could not parse pairwise JSON: {content[:200]!r}")
        data = json.loads(m.group(0))
    winner = str(data.get("winner", "")).strip().lower()
    if winner not in ("1", "2", "tie"):
        winner = "tie"
    return {"winner": winner, "justification": str(data.get("justification", ""))}


class PairwiseJudge:
    def __init__(self, judge_model: str = DEFAULT_JUDGE):
        self.judge_model = judge_model
        self.client = openai.OpenAI(api_key=_load_api_key(), base_url=BASE_URL)
        self.rubric = RUBRIC_PATH.read_text(encoding="utf-8")
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(CACHE_PATH)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS pairwise_cache "
            "(judge_model TEXT, prompt_hash TEXT, result TEXT, "
            "PRIMARY KEY (judge_model, prompt_hash))"
        )
        self.db.commit()

    def _user_prompt(self, excerpt, gold, ext1, ext2) -> str:
        return (
            f"EXCERPT:\n{excerpt}\n\n"
            f"GOLD:\n{json.dumps(gold, ensure_ascii=False, indent=2)}\n\n"
            f"EXTRACTION 1:\n{json.dumps(ext1, ensure_ascii=False, indent=2)}\n\n"
            f"EXTRACTION 2:\n{json.dumps(ext2, ensure_ascii=False, indent=2)}"
        )

    def compare_slots(self, excerpt, gold, ext1, ext2) -> dict:
        """Compare the two extractions as presented in slots 1/2 (no de-biasing here)."""
        user = self._user_prompt(excerpt, gold, ext1, ext2)
        prompt_hash = hashlib.sha256(
            (self.rubric + "\x00" + user).encode("utf-8")).hexdigest()
        row = self.db.execute(
            "SELECT result FROM pairwise_cache WHERE judge_model = ? AND prompt_hash = ?",
            (self.judge_model, prompt_hash),
        ).fetchone()
        if row:
            return {**json.loads(row[0]), "cached": True}

        kwargs = dict(
            model=self.judge_model,
            temperature=0,
            messages=[{"role": "system", "content": self.rubric},
                      {"role": "user", "content": user}],
        )
        try:
            resp = self.client.chat.completions.create(
                response_format={"type": "json_object"}, **kwargs)
        except openai.BadRequestError:
            resp = self.client.chat.completions.create(**kwargs)

        verdict = _parse_winner(resp.choices[0].message.content or "")
        self.db.execute("INSERT OR REPLACE INTO pairwise_cache VALUES (?, ?, ?)",
                        (self.judge_model, prompt_hash, json.dumps(verdict)))
        self.db.commit()
        return {**verdict, "cached": False}


def _load_predictions(model_name: str) -> dict[str, list[Triple]]:
    path = RAW_DIR / f"{model_name}.jsonl"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found — run `harness.py --model {model_name}` first.")
    preds = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            preds[r["id"]] = r["prediction"]
    return preds


def compare_models(model_a: str, model_b: str, judge_model: str, seed: int = 0) -> dict:
    dataset = {json.loads(l)["id"]: json.loads(l)
               for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip()}
    preds_a = _load_predictions(model_a)
    preds_b = _load_predictions(model_b)
    ids = [i for i in dataset if i in preds_a and i in preds_b]

    judge = PairwiseJudge(judge_model)
    rng = random.Random(seed)
    tally = Counter()  # model_a / model_b / tie
    comparisons = []

    for i in ids:
        ex = dataset[i]
        a_in_slot1 = rng.random() < 0.5  # de-bias: randomize which model is slot 1
        if a_in_slot1:
            ext1, ext2 = preds_a[i], preds_b[i]
        else:
            ext1, ext2 = preds_b[i], preds_a[i]

        v = judge.compare_slots(ex["excerpt"], ex["reference"], ext1, ext2)
        if v["winner"] == "tie":
            winner = "tie"
        elif (v["winner"] == "1") == a_in_slot1:
            winner = model_a
        else:
            winner = model_b
        tally[winner] += 1
        comparisons.append({"id": i, "slot1": model_a if a_in_slot1 else model_b,
                            "winner": winner, "justification": v["justification"],
                            "cached": v["cached"]})
        print(f"  {i} [{ex['difficulty']:<6}] winner={winner}{' [cached]' if v['cached'] else ''}")

    decisive = tally[model_a] + tally[model_b]
    result = {
        "model_a": model_a, "model_b": model_b, "judge_model": judge_model,
        "n_comparisons": len(ids),
        "wins": {model_a: tally[model_a], model_b: tally[model_b], "tie": tally["tie"]},
        "win_rate_a": tally[model_a] / decisive if decisive else 0.0,
        "comparisons": comparisons,
    }
    SCORES_DIR.mkdir(parents=True, exist_ok=True)
    out = SCORES_DIR / f"pairwise_{model_a}_vs_{model_b}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"\n{'=' * 50}")
    print(f"{model_a} vs {model_b}  (judge: {judge_model}, {len(ids)} comparisons)")
    print(f"  {model_a}: {tally[model_a]}  |  {model_b}: {tally[model_b]}  |  tie: {tally['tie']}")
    print(f"  {model_a} win rate (decisive only): {result['win_rate_a']:.2f}")
    print(f"Wrote {out}")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description="Pairwise head-to-head comparison of two models.")
    ap.add_argument("--a", required=True, help="model A (must have results/raw/<a>.jsonl)")
    ap.add_argument("--b", required=True, help="model B (must have results/raw/<b>.jsonl)")
    ap.add_argument("--judge", default=DEFAULT_JUDGE, help=f"judge model (default {DEFAULT_JUDGE})")
    ap.add_argument("--seed", type=int, default=0, help="seed for slot-order de-biasing")
    args = ap.parse_args()
    compare_models(args.a, args.b, args.judge, args.seed)


if __name__ == "__main__":
    main()
