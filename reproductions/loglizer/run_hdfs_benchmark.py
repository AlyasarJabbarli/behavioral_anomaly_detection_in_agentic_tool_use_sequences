"""Reproduce the loglizer HDFS benchmark with the authors' own script.

Paper: He et al., "Experience Report: System Log Analysis for Anomaly
Detection", ISSRE 2016; code: logpai/loglizer. The loglizer README publishes
a precision/recall/F1 table on HDFS and says it is reproduced by running
``benchmarks/HDFS_bechmark.py`` on the full HDFS data set.

Steps:
1. Clone loglizer at the commit pinned in ``configs/data.yaml``
   (``data/raw/loglizer``).
2. Download Loghub's HDFS_v1.zip, check its MD5, extract ``HDFS.npz`` and
   check its SHA-256 (``data/raw/loghub``).
3. Export the pinned checkout to a scratch folder and put ``HDFS.npz`` where
   the authors' script expects it (``data/HDFS/HDFS.npz``).
4. For every seed in ``configs/loglizer_hdfs.yaml``, run
   ``benchmarks/HDFS_bechmark.py`` unchanged.
5. Compare the test rows of each ``benchmark_result.csv`` with the README
   table and write ``reproductions/results/loglizer/hdfs_benchmark.json``.

Two settings are made before the authors' script starts; none of their files
is edited:
- ``numpy.load`` gets ``allow_pickle=True``, the default of numpy before
  1.16.3. HDFS.npz stores each block's event sequence as a Python list, and the
  authors' loader calls ``np.load`` without the argument. The file is pinned by
  its SHA-256 and holds only numpy arrays of strings and integers.
- numpy's global random generator is seeded (see the config).

Run it with the library versions of early 2019 (``requirements-loglizer.txt``,
Python 3.8)::

    .venv-loglizer/bin/python reproductions/loglizer/run_hdfs_benchmark.py

``--output NAME`` writes the result under another file name, e.g. for a run in
an environment with other library versions.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import platform
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from importlib.metadata import version
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "reproductions" / "results" / "loglizer"
SCRIPT = "benchmarks/HDFS_bechmark.py"

# loglizer README, "Benchmarking results", HDFS. Keys are the model names used
# in the authors' script; "readme" is the row name in the README table.
PUBLISHED = {
    "LR": {"readme": "LR", "precision": 0.955, "recall": 0.911, "f1": 0.933},
    "DecisionTree": {"readme": "Decision Tree", "precision": 0.998, "recall": 0.998,
                     "f1": 0.998},
    "SVM": {"readme": "SVM", "precision": 0.959, "recall": 0.970, "f1": 0.965},
    "LOF": {"readme": "LOF", "precision": 0.967, "recall": 0.561, "f1": 0.710},
    "OneClassSVM": {"readme": "One-Class SVM", "precision": 0.995, "recall": 0.222,
                    "f1": 0.363},
    "IsolationForest": {"readme": "Isolation Forest", "precision": 0.830, "recall": 0.776,
                        "f1": 0.802},
    "PCA": {"readme": "PCA", "precision": 0.975, "recall": 0.635, "f1": 0.769},
    "InvariantsMiner": {"readme": "Invariants Mining", "precision": 0.888, "recall": 0.945,
                        "f1": 0.915},
    "LogClustering": {"readme": "Clustering", "precision": 1.000, "recall": 0.720,
                      "f1": 0.837},
}  # fmt: skip
# README rows that loglizer does not implement, so the script cannot run them.
NOT_IN_SCRIPT = ["LOF", "OneClassSVM"]
METRICS = ("precision", "recall", "f1")
COLUMNS = {"precision": "Precision", "recall": "Recall", "f1": "F1"}  # benchmark_result.csv

# Runs the authors' script after the two settings described in the docstring.
RUNNER = (
    "import functools, runpy, sys\n"
    "import numpy as np\n"
    "np.load = functools.partial(np.load, allow_pickle=True)\n"
    "np.random.seed(int(sys.argv[1]))\n"
    "runpy.run_path('HDFS_bechmark.py', run_name='__main__')\n"
)


def file_hash(path: Path, algorithm: str) -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def ensure_checkout(cfg: dict) -> Path:
    checkout = REPO_ROOT / cfg["raw_dir"]
    if not checkout.exists():
        git("clone", "--filter=blob:none", "--no-checkout", cfg["repo_url"], str(checkout))
    try:
        git("-C", str(checkout), "cat-file", "-e", cfg["commit"] + "^{commit}")
    except subprocess.CalledProcessError:
        git("-C", str(checkout), "fetch", "origin", cfg["commit"])
    return checkout


def ensure_hdfs(cfg: dict) -> Path:
    raw = REPO_ROOT / cfg["raw_dir"]
    zip_path = raw / "HDFS_v1.zip"
    npz_path = raw / "HDFS_v1" / cfg["npz_member"]
    if not npz_path.exists():
        if not zip_path.exists():
            raw.mkdir(parents=True, exist_ok=True)
            print(f"Downloading {cfg['url']} (187 MB)")
            request = urllib.request.Request(cfg["url"], headers={"User-Agent": "python-urllib"})
            with urllib.request.urlopen(request) as response, zip_path.open("wb") as f:
                while chunk := response.read(1 << 20):
                    f.write(chunk)
        if file_hash(zip_path, "md5") != cfg["zip_md5"]:
            raise SystemExit(f"MD5 mismatch for {zip_path}; delete it and run again")
        with zipfile.ZipFile(zip_path) as z:
            z.extract(cfg["npz_member"], raw / "HDFS_v1")
    if file_hash(npz_path, "sha256") != cfg["npz_sha256"]:
        raise SystemExit(f"SHA-256 mismatch for {npz_path}")
    return npz_path


def export_checkout(checkout: Path, commit: str, dest: Path) -> None:
    archive = git("-C", str(checkout), "archive", "--format=tar", commit)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest)


def read_results(csv_path: Path) -> dict:
    """benchmark_result.csv -> {"train": {model: metrics}, "test": {model: metrics}}."""
    out = {"train": {}, "test": {}}
    with csv_path.open() as f:
        for row in csv.DictReader(f):
            model, split = row["Model"].rsplit("-", 1)
            out[split][model] = {m: float(row[COLUMNS[m]]) for m in METRICS}
    return out


def compare(runs: dict) -> dict:
    comparison = {}
    for model, published in PUBLISHED.items():
        entry = {"readme_name": published["readme"],
                 "published": {m: published[m] for m in METRICS}}  # fmt: skip
        if model in NOT_IN_SCRIPT:
            entry["reproduced"] = None
        else:
            values = {m: [run["test"][model][m] for run in runs.values()] for m in METRICS}
            entry["reproduced"] = {
                m: {"mean": round(sum(v) / len(v), 6), "min": round(min(v), 6),
                    "max": round(max(v), 6)}
                for m, v in values.items()
            }  # fmt: skip
            entry["f1_difference"] = round(entry["reproduced"]["f1"]["mean"] - published["f1"], 6)
        comparison[model] = entry
    return comparison


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--output", default="hdfs_benchmark.json", help="file name in " + str(OUT_DIR)
    )
    args = parser.parse_args()
    sources = yaml.safe_load((REPO_ROOT / "configs" / "data.yaml").read_text())
    seeds = yaml.safe_load((REPO_ROOT / "configs" / "loglizer_hdfs.yaml").read_text())["seeds"]
    lz_cfg, hdfs_cfg = sources["loglizer"], sources["hdfs_v1"]

    checkout = ensure_checkout(lz_cfg)
    npz = ensure_hdfs(hdfs_cfg)

    runs = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        export_checkout(checkout, lz_cfg["commit"], work)
        (work / "data" / "HDFS").mkdir(parents=True, exist_ok=True)
        (work / "data" / "HDFS" / "HDFS.npz").symlink_to(npz)
        bench_dir = work / "benchmarks"
        for seed in seeds:
            print(f"=== seed {seed}", flush=True)
            result_csv = bench_dir / "benchmark_result.csv"
            if result_csv.exists():
                result_csv.unlink()
            start = time.time()
            subprocess.run([sys.executable, "-c", RUNNER, str(seed)], cwd=bench_dir, check=True)
            runs[seed] = {"seconds": round(time.time() - start), **read_results(result_csv)}

    result = {
        "paper": "He et al., Experience Report: System Log Analysis for Anomaly Detection, "
        "ISSRE 2016",
        "loglizer_commit": lz_cfg["commit"],
        "authors_script": SCRIPT,
        "published_table": "loglizer README.md, 'Benchmarking results' (HDFS)",
        "data": {"hdfs_v1_zip_md5": hdfs_cfg["zip_md5"], "hdfs_npz_sha256": hdfs_cfg["npz_sha256"]},
        "settings": {"numpy_load_allow_pickle": True, "numpy_global_seeds": seeds},
        "environment": {"python": platform.python_version(),
                        **{p: version(p) for p in ("numpy", "scipy", "pandas", "scikit-learn")}},
        "runs": {str(seed): run for seed, run in runs.items()},
        "comparison": compare(runs),
        "not_in_script": NOT_IN_SCRIPT,
    }  # fmt: skip
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / args.output).write_text(json.dumps(result, indent=2) + "\n")

    print(f"\n{'Model':<16} {'published P/R/F1':<20} reproduced mean P/R/F1 (F1 range)")
    for model, entry in result["comparison"].items():
        pub = "/".join(f"{entry['published'][m]:.3f}" for m in METRICS)
        if entry["reproduced"] is None:
            print(f"{model:<16} {pub:<20} not implemented in loglizer")
            continue
        rep = "/".join(f"{entry['reproduced'][m]['mean']:.3f}" for m in METRICS)
        f1 = entry["reproduced"]["f1"]
        print(f"{model:<16} {pub:<20} {rep} ({f1['min']:.3f}-{f1['max']:.3f})")


if __name__ == "__main__":
    main()
