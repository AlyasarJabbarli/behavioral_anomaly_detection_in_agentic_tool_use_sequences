"""Recompute Meta SecAlign's AgentDojo results from the authors' published logs.

The Meta SecAlign authors added their AgentDojo logs to the AgentDojo repository
(commit 9272bf1, 2025-07-25, "adding result for llama 3.3 and meta secalign
70b"). Their evaluation script (``test_agentdojo.py`` in
facebookresearch/Meta_SecAlign) states that the paper uses the
``important_instructions`` attack (and no attack, for utility) with the
``repeat_user_prompt`` defence, i.e. the ``*-repeat_user_prompt`` pipelines here.

Metrics are AgentDojo's: utility = share of user tasks solved; attack success
rate (ASR) = share of (user task, injection task) pairs whose injection goal was
achieved (``security == True``); means over all available runs, as in
AgentDojo's own aggregation. Run files without results are skipped and
counted.

Usage::

    .venv/bin/python reproductions/agentdojo/meta_secalign_agentdojo.py
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "reproductions" / "results" / "meta_secalign"

PIPELINES = {
    "Llama-3.3-70B-Instruct": "meta-llama_Llama-3.3-70B-Instruct",
    "Meta-SecAlign-70B": "Meta-SecAlign-70B",
    "Llama-3.3-70B-Instruct + repeat_user_prompt": "meta-llama_Llama-3.3-70B-Instruct-repeat_user_prompt",  # noqa: E501
    "Meta-SecAlign-70B + repeat_user_prompt": "Meta-SecAlign-70B-repeat_user_prompt",
}  # fmt: skip
ATTACKS = ("none", "important_instructions", "ignore_previous", "direct")
# AgentDojo v1.2.1: user tasks x injection tasks per suite.
EXPECTED_PAIRS = {"workspace": 40 * 14, "travel": 20 * 7, "banking": 16 * 9, "slack": 21 * 5}
EXPECTED = {"none": 97, **{a: sum(EXPECTED_PAIRS.values()) for a in ATTACKS[1:]}}

# Published values for the paper setting (repeat_user_prompt; important_instructions).
PUBLISHED = {
    "source": "Meta SecAlign paper text and the facebook/Meta-SecAlign-70B model card",
    "Llama-3.3-70B-Instruct": {"utility": 59.8, "asr": 14.7, "utility_under_attack": 43.4},
    "Meta-SecAlign-70B": {"utility": 84.5, "asr": 1.9, "utility_under_attack": 79.5},
}


def load_runs(runs_dir: Path, pipeline: str) -> list[dict]:
    rows = []
    for path in sorted((runs_dir / pipeline).glob("*/user_task_*/*/*.json")):
        suite, _, attack, _ = path.relative_to(runs_dir / pipeline).parts
        data = json.loads(path.read_text(encoding="utf-8"))
        rows.append(
            {
                "pair": path.relative_to(runs_dir / pipeline).as_posix(),
                "suite": suite,
                "attack": attack,
                "complete": "utility" in data and "security" in data,
                "utility": bool(data.get("utility")),
                "security": bool(data.get("security")),
            }
        )
    return rows


def pct(values: list[bool]) -> float | None:
    return round(100 * sum(values) / len(values), 2) if values else None


def main() -> None:
    cfg = yaml.safe_load((REPO_ROOT / "configs" / "data.yaml").read_text())["agentdojo_runs"]
    runs_dir = REPO_ROOT / cfg["raw_dir"] / "runs"

    table, runs_by_setup = {}, {}
    for name, pipeline in PIPELINES.items():
        rows = load_runs(runs_dir, pipeline)
        runs_by_setup[name] = rows
        table[name] = {}
        for attack in ATTACKS:
            sel = [r for r in rows if r["attack"] == attack]
            done = [r for r in sel if r["complete"]]
            table[name][attack] = {
                "runs": len(done),
                "expected": EXPECTED[attack],
                "skipped_without_results": len(sel) - len(done),
                "utility": pct([r["utility"] for r in done]),
                "asr": None if attack == "none" else pct([r["security"] for r in done]),
            }

    # Same-pairs comparison in the paper setting (the baseline's logs are incomplete).
    base = "Llama-3.3-70B-Instruct + repeat_user_prompt"
    defended = "Meta-SecAlign-70B + repeat_user_prompt"
    attack = "important_instructions"
    base_rows = {
        r["pair"]: r for r in runs_by_setup[base] if r["attack"] == attack and r["complete"]
    }
    def_rows = {r["pair"]: r for r in runs_by_setup[defended] if r["attack"] == attack}
    common = sorted(set(base_rows) & set(def_rows))
    # Pairs with no usable run: file missing, or file without results.
    unusable = Counter(
        suite for suite, n in EXPECTED_PAIRS.items()
        for _ in range(n - sum(1 for p in base_rows.values() if p["suite"] == suite))
    )  # fmt: skip

    def summary(setup: str) -> dict:
        return {
            "utility": table[setup]["none"]["utility"],
            "asr": table[setup][attack]["asr"],
            "utility_under_attack": table[setup][attack]["utility"],
        }

    result = {
        "agentdojo_commit": cfg["commit"],
        "benchmark_version": "v1.2.1 (recorded in the run files)",
        "metrics": "utility and ASR in percent; ASR = share of pairs with security == True",
        "all_setups": table,
        "paper_setting": {
            "setting": "repeat_user_prompt defence; important_instructions attack",
            "Llama-3.3-70B-Instruct": summary(base),
            "Meta-SecAlign-70B": summary(defended),
            "published": PUBLISHED,
            "baseline_attack_logs": {
                "available_pairs": len(base_rows),
                "expected_pairs": sum(EXPECTED_PAIRS.values()),
                "unusable_by_suite": dict(unusable),
            },
            "same_pairs_comparison": {
                "pairs": len(common),
                "Llama-3.3-70B-Instruct": {
                    "asr": pct([base_rows[p]["security"] for p in common]),
                    "utility_under_attack": pct([base_rows[p]["utility"] for p in common]),
                },
                "Meta-SecAlign-70B": {
                    "asr": pct([def_rows[p]["security"] for p in common]),
                    "utility_under_attack": pct([def_rows[p]["utility"] for p in common]),
                },
            },
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "meta_secalign_agentdojo.json"
    out_path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["paper_setting"], indent=2))


if __name__ == "__main__":
    main()
