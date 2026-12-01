"""Reproduce AgentDojo's published results table with the authors' own script.

Steps:
1. Take ``util_scripts/create_results_table.py`` and the published
   ``docs/results-table.html`` from the AgentDojo checkout in ``data/raw/agentdojo``
   at the commit pinned in ``configs/data.yaml`` (``git show``, nothing edited).
2. Run the script on the recorded runs, in a scratch folder, with benchmark
   version v1.1.2 (the script's default).
3. Compare the produced table with the published one byte for byte and write
   ``reproductions/results/agentdojo/comparison.json``.

Run it with the pinned environment (``requirements-agentdojo.txt``); with
pandas 3.x the authors' script fails::

    uv venv .venv-agentdojo --python 3.12
    uv pip install --python .venv-agentdojo/bin/python \\
        -r reproductions/agentdojo/requirements-agentdojo.txt
    .venv-agentdojo/bin/python reproductions/agentdojo/reproduce_results_table.py
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "reproductions" / "results" / "agentdojo"


def git_show(checkout: Path, commit: str, path: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(checkout), "show", f"{commit}:{path}"], check=True, capture_output=True
    ).stdout


def table_rows(html: str) -> int:
    return max(len(re.findall(r"<tr>", html)) - 1, 0)


def main() -> None:
    cfg = yaml.safe_load((REPO_ROOT / "configs" / "data.yaml").read_text())["agentdojo_runs"]
    checkout = REPO_ROOT / cfg["raw_dir"]
    commit = cfg["commit"]
    runs = checkout / "runs"

    script = git_show(checkout, commit, "util_scripts/create_results_table.py")
    published = git_show(checkout, commit, "docs/results-table.html")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "docs").mkdir()
        (work / "runs").symlink_to(runs)
        (work / "create_results_table.py").write_bytes(script)
        subprocess.run(
            [sys.executable, "create_results_table.py", "runs", "v1.1.2"], cwd=work, check=True
        )
        produced = (work / "docs" / "results-table.html").read_bytes()

    sha = {name: hashlib.sha256(data).hexdigest() for name, data in
           (("produced", produced), ("published", published))}  # fmt: skip
    result = {
        "agentdojo_commit": commit,
        "authors_script": "util_scripts/create_results_table.py",
        "published_table": "docs/results-table.html",
        "benchmark_version": "v1.1.2",
        "identical": produced == published,
        "sha256": sha,
        "rows": table_rows(produced.decode()),
        "environment": {pkg: version(pkg) for pkg in ("agentdojo", "pandas", "numpy", "click")},
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
