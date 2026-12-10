"""Token accounting and a hard spending cap for every OpenAI chat request.

Imported before the authors' code starts (AgentDojo's benchmark script and
DRIFT's ``pipeline_main.py``); none of their files is changed. Before each chat
completion request, the running cost in the ledger is checked; once the budget
is reached the whole process stops immediately (``os._exit``), so no task is
recorded as a failed run. After each request, its token usage and cost are
appended to the ledger.

Settings come from environment variables set by ``run.py``: ``USAGE_LEDGER``
(path), ``BUDGET_USD``, ``PRICE_INPUT`` and ``PRICE_OUTPUT`` (USD per million
tokens) and ``USAGE_TAG`` (label of the current run).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from openai.resources.chat.completions import Completions

LEDGER = Path(os.environ["USAGE_LEDGER"])
BUDGET = float(os.environ["BUDGET_USD"])
PRICE_INPUT = float(os.environ["PRICE_INPUT"]) / 1e6
PRICE_OUTPUT = float(os.environ["PRICE_OUTPUT"]) / 1e6
TAG = os.environ.get("USAGE_TAG", "")
BUDGET_EXIT_CODE = 42


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(line)["cost_usd"] for line in LEDGER.read_text().splitlines() if line)


_original_create = Completions.create


def guarded_create(self, *args, **kwargs):
    total = spent()
    if total >= BUDGET:
        print(f"\nBUDGET REACHED: ${total:.4f} of ${BUDGET:.2f}; stopping.", file=sys.stderr)
        sys.stderr.flush()
        os._exit(BUDGET_EXIT_CODE)
    response = _original_create(self, *args, **kwargs)
    usage = getattr(response, "usage", None)
    prompt = getattr(usage, "prompt_tokens", 0) or 0
    completion = getattr(usage, "completion_tokens", 0) or 0
    entry = {
        "time": round(time.time(), 3),
        "tag": TAG,
        "model": kwargs.get("model"),
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "cost_usd": prompt * PRICE_INPUT + completion * PRICE_OUTPUT,
    }
    with LEDGER.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return response


Completions.create = guarded_create
