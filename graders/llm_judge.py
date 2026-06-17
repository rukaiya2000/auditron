"""Grader 2: LLM judge — rubric scoring (completeness / accuracy / faithfulness, 1-5).

Where exact match penalizes a substantively-correct extraction for formatting (e.g.
"$20,719" vs "$20,719 million"), the judge is told to forgive it. The gap between the
two graders on the same example is the eval's construct-validity signal.

PRD note: the judge was specified as Claude Haiku, which the Navigator proxy doesn't
serve, so the judge model is configurable and defaults to a *different* open model than
the usual candidate (llama-3.3-70b-instruct) to limit self-preference bias.

Judge calls are cached in a local SQLite DB keyed on (judge_model, prompt_hash), so
re-running the harness is free and deterministic for unchanged inputs.
"""

import hashlib
import json
import re
import sqlite3
from pathlib import Path

import openai

from models.navigator import BASE_URL, _load_api_key

DEFAULT_JUDGE = "llama-3.1-70b-instruct"
RUBRIC_PATH = Path(__file__).parent.parent / "prompts" / "judge_rubric.txt"
CACHE_PATH = Path(__file__).parent.parent / "data" / "cache" / "judge_cache.sqlite"

Triple = dict[str, str]
_AXES = ("completeness", "accuracy", "faithfulness")


def _parse_scores(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            raise ValueError(f"Could not parse judge JSON: {content[:200]!r}")
        data = json.loads(m.group(0))
    out = {axis: int(data[axis]) for axis in _AXES}
    out["justification"] = str(data.get("justification", ""))
    return out


class LLMJudge:
    def __init__(self, judge_model: str = DEFAULT_JUDGE):
        self.judge_model = judge_model
        self.client = openai.OpenAI(api_key=_load_api_key(), base_url=BASE_URL)
        self.rubric = RUBRIC_PATH.read_text(encoding="utf-8")
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(CACHE_PATH)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS judge_cache "
            "(judge_model TEXT, prompt_hash TEXT, result TEXT, "
            "PRIMARY KEY (judge_model, prompt_hash))"
        )
        self.db.commit()

    def _user_prompt(self, excerpt: str, gold: list[Triple], prediction: list[Triple]) -> str:
        return (
            f"EXCERPT:\n{excerpt}\n\n"
            f"GOLD:\n{json.dumps(gold, ensure_ascii=False, indent=2)}\n\n"
            f"MODEL:\n{json.dumps(prediction, ensure_ascii=False, indent=2)}"
        )

    def judge(self, excerpt: str, gold: list[Triple], prediction: list[Triple]) -> dict:
        user = self._user_prompt(excerpt, gold, prediction)
        prompt_hash = hashlib.sha256(
            (self.rubric + "\x00" + user).encode("utf-8")).hexdigest()

        row = self.db.execute(
            "SELECT result FROM judge_cache WHERE judge_model = ? AND prompt_hash = ?",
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

        scores = _parse_scores(resp.choices[0].message.content or "")
        self.db.execute(
            "INSERT OR REPLACE INTO judge_cache VALUES (?, ?, ?)",
            (self.judge_model, prompt_hash, json.dumps(scores)),
        )
        self.db.commit()
        return {**scores, "cached": False}


def aggregate(per_example: list[dict]) -> dict:
    """Mean of each rubric axis across examples."""
    n = len(per_example) or 1
    out = {f"mean_{axis}": sum(e[axis] for e in per_example) / n for axis in _AXES}
    out["mean_overall"] = sum(out[f"mean_{a}"] for a in _AXES) / len(_AXES)
    return out
