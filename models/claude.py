"""Claude (Anthropic) extraction model wrapper.

Model under test per the PRD: "Claude Sonnet" -> claude-sonnet-4-6, temperature 0.

Design notes:
- Structured outputs (output_format / Pydantic) guarantee the response is a parseable
  list of triples, so the harness never has to salvage JSON from prose.
- The static extraction prompt is sent as a cached system prefix. (The prefix may sit
  below Sonnet 4.6's ~2048-token cache minimum, in which case caching is a no-op — it's
  harmless, and the larger caching win in this suite is the SQLite judge cache.)
- Thinking is disabled and temperature is 0 for the most deterministic extraction.
"""

from pathlib import Path

import anthropic
from pydantic import BaseModel

MODEL_ID = "claude-sonnet-4-6"
PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "extraction.txt"


class _Triple(BaseModel):
    metric: str
    value: str
    period: str


class _Triples(BaseModel):
    triples: list[_Triple]


class ClaudeModel:
    name = "claude"

    def __init__(self, model_id: str = MODEL_ID):
        self.model_id = model_id
        self.client = anthropic.Anthropic()
        self.system_prompt = PROMPT_PATH.read_text(encoding="utf-8")

    def extract(self, excerpt: str) -> list[dict[str, str]]:
        response = self.client.messages.parse(
            model=self.model_id,
            max_tokens=4096,
            temperature=0,
            thinking={"type": "disabled"},
            system=[{
                "type": "text",
                "text": self.system_prompt,
                "cache_control": {"type": "ephemeral"},
            }],
            messages=[{"role": "user", "content": f"Excerpt:\n\n{excerpt}"}],
            output_format=_Triples,
        )

        if response.stop_reason == "refusal":
            raise RuntimeError(f"Claude refused extraction: {response.stop_details}")
        if response.stop_reason == "max_tokens":
            raise RuntimeError("Extraction hit max_tokens — output truncated; raise max_tokens")

        parsed = response.parsed_output  # _Triples
        return [t.model_dump() for t in parsed.triples]
