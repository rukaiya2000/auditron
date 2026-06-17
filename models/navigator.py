"""Navigator (UF AI) extraction wrapper — OpenAI-compatible LiteLLM proxy.

The proxy at api.ai.it.ufl.edu fronts many open-weight models (gpt-oss-120b,
llama-3.3-70b, gemma-3-27b, mistral-small-3.1, nemotron-*, ...) behind one
OpenAI-compatible endpoint. A single wrapper parameterized by model id therefore
serves every model under test:

    NavigatorModel("gpt-oss-120b").extract(excerpt)
    NavigatorModel("llama-3.3-70b-instruct").extract(excerpt)

Auth: reads OPENAI_API_KEY from the environment, falling back to the project .env.
Output: open models don't reliably support strict json_schema, so we request a JSON
object (json_object mode) and parse defensively.
"""

import json
import os
import re
from pathlib import Path

import openai

BASE_URL = "https://api.ai.it.ufl.edu/v1"
PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "extraction.txt"
ENV_PATH = Path(__file__).parent.parent / ".env"

_FORMAT_INSTRUCTION = (
    'Respond with ONLY a single JSON object of the form '
    '{"triples": [{"metric": "...", "value": "...", "period": "..."}]}. '
    "No prose, no code fences."
)


def _load_api_key() -> str:
    key = os.environ.get("OPENAI_API_KEY")
    if not key and ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            if line.startswith("OPENAI_API_KEY="):
                key = line.split("=", 1)[1].strip()
                break
    if not key:
        raise RuntimeError("OPENAI_API_KEY not set (env or .env)")
    return key


def _parse_triples(content: str) -> list[dict[str, str]]:
    text = content.strip()
    if text.startswith("```"):  # strip ```json ... ``` fences
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}|\[.*\]", text, re.DOTALL)  # salvage embedded JSON
        if not m:
            raise ValueError(f"Could not parse JSON from model output: {content[:200]!r}")
        data = json.loads(m.group(0))
    rows = data.get("triples", []) if isinstance(data, dict) else data
    return [{"metric": str(r.get("metric", "")),
             "value": str(r.get("value", "")),
             "period": str(r.get("period", ""))}
            for r in rows]


class NavigatorModel:
    def __init__(self, model_id: str):
        self.model_id = model_id
        self.name = model_id  # used in results filenames; proxy ids are path-safe
        self.client = openai.OpenAI(api_key=_load_api_key(), base_url=BASE_URL)
        self.system_prompt = PROMPT_PATH.read_text(encoding="utf-8") + "\n\n" + _FORMAT_INSTRUCTION

    def extract(self, excerpt: str) -> list[dict[str, str]]:
        kwargs = dict(
            model=self.model_id,
            temperature=0,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": f"Excerpt:\n\n{excerpt}"},
            ],
        )
        try:
            resp = self.client.chat.completions.create(
                response_format={"type": "json_object"}, **kwargs)
        except openai.BadRequestError:
            resp = self.client.chat.completions.create(**kwargs)  # model lacks json mode
        return _parse_triples(resp.choices[0].message.content or "")
