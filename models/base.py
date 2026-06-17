"""Common interface for models under test.

Every model wrapper (claude.py, openai_model.py, gemini.py, navigator.py) exposes
the same surface so harness.py can run them interchangeably:

    model.name                  -> short identifier used in results filenames
    model.extract(excerpt: str) -> list[{"metric", "value", "period"}]

extract() must return a list of plain dicts with exactly those three string keys.
"""

from typing import Protocol


Triple = dict[str, str]  # {"metric": ..., "value": ..., "period": ...}


class Model(Protocol):
    name: str

    def extract(self, excerpt: str) -> list[Triple]:
        """Return the (metric, value, period) triples extracted from `excerpt`."""
        ...
