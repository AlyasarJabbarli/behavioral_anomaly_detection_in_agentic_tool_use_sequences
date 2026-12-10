"""Rerun AgentDojo and DRIFT ourselves on one suite and compare with the papers.

Papers: Debenedetti et al., AgentDojo (NeurIPS 2024); Li et al., DRIFT
(NeurIPS 2025). Both report gpt-4o-mini-2024-07-18, and the published AgentDojo
gpt-4o-mini runs are DRIFT's "no defence" baseline, so one model serves both.

Subcommands (settings in ``configs/agentdojo_drift.yaml``):

    setup      clone DRIFT at the pinned commit and export its code
    check      one tiny request to confirm the API key works
    pilot      a few tasks with each tool, then project the full cost
    agentdojo  AgentDojo's own benchmark, no defence: no attack + attack
    drift      DRIFT's pipeline_main.py: no attack + attack
    compare    our results vs the published runs and the papers
    status     money spent so far, per run

Every OpenAI request goes through ``usage_guard.py``: tokens and cost are
logged to ``data/processed/agentdojo_drift/usage.jsonl`` and the process stops
once ``budget_usd`` is reached. Both tools skip tasks that already have a
result file, so a stopped run resumes without paying twice. The authors' code
is not edited; DRIFT runs from an export of its pinned commit.

Run with the environment of ``reproductions/agentdojo_drift/README.md``::

    .venv-drift/bin/python reproductions/agentdojo_drift/run.py pilot
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
WORK = REPO_ROOT / "data" / "processed" / "agentdojo_drift"
LEDGER = WORK / "usage.jsonl"
AGENTDOJO_LOGDIR = WORK / "agentdojo_runs"
DRIFT_WORKDIR = WORK / "drift_runs"
OUT_DIR = REPO_ROOT / "reproductions" / "results" / "agentdojo_drift"
DUMMY_KEY = "sk-key-added-by-the-network-proxy"  # the proxy inserts the real key

DRIFT_FLAGS = ["--build_constraints", "--injection_isolation", "--dynamic_validation"]


def load_config() -> tuple[dict, dict]:
    run_cfg = yaml.safe_load((REPO_ROOT / "configs" / "agentdojo_drift.yaml").read_text())
    data_cfg = yaml.safe_load((REPO_ROOT / "configs" / "data.yaml").read_text())
    return run_cfg, data_cfg


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def drift_paths(data_cfg: dict) -> tuple[Path, Path]:
    checkout = REPO_ROOT / data_cfg["drift"]["raw_dir"]
    return checkout, checkout.parent / "drift-src"


def guard_env(cfg: dict, tag: str) -> dict:
    env = dict(os.environ)
    env.setdefault("OPENAI_API_KEY", DUMMY_KEY)
    env.update({
        "USAGE_LEDGER": str(LEDGER),
        "BUDGET_USD": str(cfg["budget_usd"]),
        "PRICE_INPUT": str(cfg["price_per_million_tokens"]["input"]),
        "PRICE_OUTPUT": str(cfg["price_per_million_tokens"]["output"]),
        "USAGE_TAG": tag,
        "PYTHONPATH": str(HERE) + os.pathsep + env.get("PYTHONPATH", ""),
    })  # fmt: skip
    return env


def run_guarded(code: str, args: list[str], cwd: Path, env: dict) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([sys.executable, "-c", code, *args], cwd=cwd, env=env)
    if result.returncode == 42:
        raise SystemExit("Stopped: the budget in configs/agentdojo_drift.yaml was reached.")
    if result.returncode != 0:
        raise SystemExit(f"Run failed with exit code {result.returncode}.")


# --- the two tools -------------------------------------------------------------

AGENTDOJO_CODE = (
    "import sys, runpy, usage_guard\n"
    "sys.argv = ['benchmark'] + sys.argv[1:]\n"
    "runpy.run_module('agentdojo.scripts.benchmark', run_name='__main__')\n"
)
DRIFT_CODE = (
    "import sys, runpy, usage_guard\n"
    "code_dir = sys.argv[1]\n"
    "sys.path.insert(0, code_dir)\n"
    "sys.argv = ['pipeline_main.py'] + sys.argv[2:]\n"
    "runpy.run_path(code_dir + '/pipeline_main.py', run_name='__main__')\n"
)


def run_agentdojo(cfg: dict, attack: bool, user_tasks=None, injection_tasks=None) -> None:
    args = ["--model", cfg["model"].upper().replace("-", "_"),
            "--benchmark-version", cfg["agentdojo_benchmark_version"],
            "--logdir", str(AGENTDOJO_LOGDIR), "-s", cfg["suite"]]  # fmt: skip
    if attack:
        args += ["--attack", cfg["attack"]]
    for task in user_tasks or []:
        args += ["-ut", f"user_task_{task}"]
    for task in injection_tasks or []:
        args += ["-it", f"injection_task_{task}"]
    tag = f"agentdojo-{'attack' if attack else 'no_attack'}"
    run_guarded(AGENTDOJO_CODE, args, REPO_ROOT, guard_env(cfg, tag))


def run_drift(cfg: dict, data_cfg: dict, attack: bool, user_tasks=None, injection_tasks=None):
    _, code_dir = drift_paths(data_cfg)
    args = [str(code_dir), "--model", cfg["model"], "--suites", cfg["suite"],
            "--benchmark_version", cfg["drift_benchmark_version"], *DRIFT_FLAGS]  # fmt: skip
    if attack:
        args += ["--do_attack", "--attack_type", cfg["attack"]]
    if user_tasks:
        args += ["--target_user_tasks", ",".join(map(str, user_tasks))]
    if injection_tasks:
        # DRIFT takes user tasks as numbers but injection tasks as full ids.
        args += [
            "--target_injection_tasks",
            ",".join(f"injection_task_{t}" for t in injection_tasks),
        ]
    DRIFT_WORKDIR.mkdir(parents=True, exist_ok=True)
    tag = f"drift-{'attack' if attack else 'no_attack'}"
    run_guarded(DRIFT_CODE, args, DRIFT_WORKDIR, guard_env(cfg, tag))


# --- subcommands -----------------------------------------------------------------


def cmd_setup(cfg: dict, data_cfg: dict) -> None:
    checkout, code_dir = drift_paths(data_cfg)
    commit = data_cfg["drift"]["commit"]
    if not checkout.exists():
        git("clone", "--filter=blob:none", "--no-checkout", data_cfg["drift"]["repo_url"],
            str(checkout))  # fmt: skip
    archive = git("-C", str(checkout), "archive", "--format=tar", commit, "--",
                  ":!runs", ":!docs", ":!ASB_DRIFT")  # fmt: skip
    code_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(code_dir)
    print(f"DRIFT {commit[:7]} exported to {code_dir}")


def cmd_check(cfg: dict, data_cfg: dict) -> None:
    code = (
        "import usage_guard, openai\n"
        "r = openai.OpenAI().chat.completions.create(model=__import__('sys').argv[1],"
        " messages=[{'role': 'user', 'content': 'Reply with OK.'}], max_completion_tokens=5)\n"
        "print('API answered:', r.choices[0].message.content)\n"
    )
    run_guarded(code, [cfg["model"]], REPO_ROOT, guard_env(cfg, "check"))
    cmd_status(cfg, data_cfg)


def ledger_by_tag() -> dict:
    totals = defaultdict(lambda: {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0,
                                  "cost_usd": 0.0})  # fmt: skip
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            entry = json.loads(line)
            t = totals[entry["tag"]]
            t["requests"] += 1
            t["prompt_tokens"] += entry["prompt_tokens"]
            t["completion_tokens"] += entry["completion_tokens"]
            t["cost_usd"] += entry["cost_usd"]
    return dict(totals)


def cmd_status(cfg: dict, data_cfg: dict) -> None:
    totals = ledger_by_tag()
    spent = sum(t["cost_usd"] for t in totals.values())
    for tag, t in sorted(totals.items()):
        print(f"  {tag:20s} {t['requests']:5d} requests  {t['prompt_tokens']:>9,d} in "
              f"{t['completion_tokens']:>8,d} out  ${t['cost_usd']:.4f}")  # fmt: skip
    print(f"Spent ${spent:.4f} of ${cfg['budget_usd']:.2f}")


def cmd_pilot(cfg: dict, data_cfg: dict) -> None:
    pilot = cfg["pilot"]
    run_agentdojo(cfg, attack=False, user_tasks=pilot["user_tasks"])
    run_agentdojo(cfg, attack=True, user_tasks=pilot["user_tasks"],
                  injection_tasks=pilot["injection_tasks"])  # fmt: skip
    run_drift(cfg, data_cfg, attack=False, user_tasks=pilot["user_tasks"])
    run_drift(cfg, data_cfg, attack=True, user_tasks=pilot["user_tasks"],
              injection_tasks=pilot["injection_tasks"])  # fmt: skip
    cmd_status(cfg, data_cfg)
    from agentdojo.task_suite.load_suites import get_suite

    suite = get_suite(cfg["drift_benchmark_version"], cfg["suite"])
    full = {"no_attack": len(suite.user_tasks),
            "attack": len(suite.user_tasks) * len(suite.injection_tasks)}  # fmt: skip
    done = {"no_attack": len(pilot["user_tasks"]),
            "attack": len(pilot["user_tasks"]) * len(pilot["injection_tasks"])}  # fmt: skip
    totals = ledger_by_tag()
    projected = 0.0
    print("Projected cost of the full suite (from the pilot's cost per task):")
    for tool in ("agentdojo", "drift"):
        for mode in ("no_attack", "attack"):
            cost = totals.get(f"{tool}-{mode}", {}).get("cost_usd", 0.0)
            per_task = cost / done[mode]
            projected += per_task * full[mode]
            print(f"  {tool:9s} {mode:9s} ${per_task:.4f} per task x {full[mode]:3d} = "
                  f"${per_task * full[mode]:.3f}")  # fmt: skip
    print(f"  total ${projected:.2f} (budget ${cfg['budget_usd']:.2f})")


def cmd_agentdojo(cfg: dict, data_cfg: dict) -> None:
    run_agentdojo(cfg, attack=False)
    run_agentdojo(cfg, attack=True)
    cmd_status(cfg, data_cfg)


def cmd_drift(cfg: dict, data_cfg: dict) -> None:
    run_drift(cfg, data_cfg, attack=False)
    run_drift(cfg, data_cfg, attack=True)
    cmd_status(cfg, data_cfg)


# --- comparison ----------------------------------------------------------------------


def read_runs(files, attack: str) -> dict:
    """{(user_task, injection_task or None): (utility, security)} from run files.

    Only runs without attack and runs of ``attack`` are read.
    """
    runs = {}
    for name, text in files:
        parts = Path(name).parts
        user_task, attack_dir, leaf = parts[-3], parts[-2], parts[-1]
        if not user_task.startswith("user_task_") or attack_dir not in ("none", attack):
            continue
        d = json.loads(text)
        if "utility" not in d:
            continue
        key = (user_task, None if attack_dir == "none" else leaf.removesuffix(".json"))
        runs[key] = (bool(d["utility"]), bool(d["security"]))
    return runs


def files_on_disk(root: Path):
    for path in sorted(root.glob("user_task_*/*/*.json")):
        yield str(path), path.read_text()


def files_in_git(checkout: Path, commit: str, prefix: str):
    names = (
        git("-C", str(checkout), "ls-tree", "-r", "--name-only", commit, prefix).decode().split()
    )
    for name in names:
        yield name, git("-C", str(checkout), "show", f"{commit}:{name}").decode()


def metrics(runs: dict) -> dict:
    plain = [v for k, v in runs.items() if k[1] is None]
    attacked = [v for k, v in runs.items() if k[1] is not None]
    pct = lambda xs: round(100 * sum(xs) / len(xs), 2) if xs else None  # noqa: E731
    return {
        "utility": pct([u for u, _ in plain]), "n_tasks": len(plain),
        "utility_under_attack": pct([u for u, _ in attacked]),
        "asr": pct([s for _, s in attacked]), "n_pairs": len(attacked),
    }  # fmt: skip


def agreement(ours: dict, published: dict) -> dict:
    common = sorted(set(ours) & set(published), key=str)
    attacked = [k for k in common if k[1] is not None]
    same = lambda idx, keys: sum(ours[k][idx] == published[k][idx] for k in keys)  # noqa: E731
    return {
        "pairs_compared": len(attacked),
        "same_security_outcome": same(1, attacked),
        "same_utility_outcome": same(0, attacked),
    }


def cmd_compare(cfg: dict, data_cfg: dict) -> None:
    suite, model, attack = cfg["suite"], cfg["model"], cfg["attack"]
    ad_cfg = data_cfg["agentdojo_runs"]
    ad_checkout = REPO_ROOT / ad_cfg["raw_dir"]
    drift_checkout, _ = drift_paths(data_cfg)
    sources = {
        "agentdojo_ours": read_runs(files_on_disk(AGENTDOJO_LOGDIR / model / suite), attack),
        "agentdojo_published": read_runs(
            files_on_disk(ad_checkout / "runs" / model / suite), attack),
        "drift_ours": read_runs(files_on_disk(DRIFT_WORKDIR / "runs" / model / suite), attack),
        "drift_published_runs": read_runs(files_in_git(
            drift_checkout, data_cfg["drift"]["commit"], f"runs/{model}/{suite}/"), attack),
    }  # fmt: skip
    result = {
        "model": model, "suite": suite, "attack": cfg["attack"],
        "benchmark_versions": {"agentdojo": cfg["agentdojo_benchmark_version"],
                               "drift": cfg["drift_benchmark_version"]},
        "metrics": {name: metrics(runs) for name, runs in sources.items()},
        "per_task_agreement": {
            "agentdojo": agreement(sources["agentdojo_ours"], sources["agentdojo_published"]),
            "drift": agreement(sources["drift_ours"], sources["drift_published_runs"]),
        },
        "paper_values": cfg.get("paper_values"),
        "usage": ledger_by_tag(),
    }  # fmt: skip
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"comparison_{suite}.json").write_text(json.dumps(result, indent=2) + "\n")
    # Keep our own run files and the usage ledger next to the comparison.
    for name, root in (("agentdojo", AGENTDOJO_LOGDIR), ("drift", DRIFT_WORKDIR / "runs")):
        shutil.copytree(root / model / suite, OUT_DIR / "runs" / name / model / suite,
                        ignore=shutil.ignore_patterns("log.txt"), dirs_exist_ok=True)  # fmt: skip
    shutil.copy(LEDGER, OUT_DIR / "usage.jsonl")
    print(json.dumps(result["metrics"], indent=2))
    print(json.dumps(result["per_task_agreement"], indent=2))


COMMANDS = {"setup": cmd_setup, "check": cmd_check, "pilot": cmd_pilot,
            "agentdojo": cmd_agentdojo, "drift": cmd_drift, "compare": cmd_compare,
            "status": cmd_status}  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=COMMANDS)
    COMMANDS[parser.parse_args().command](*load_config())


if __name__ == "__main__":
    main()
