"""Describe the layout of Hackett et al.'s released dataset (step 1 of 2).

The dataset (Mindgard/evaded-prompt-injection-and-jailbreak-samples) is gated,
so its column names are not visible without access. This script lists every
data file, its columns, row counts, the categories of low-cardinality columns,
and two truncated example rows, and writes them to
``results/hackett_dataset_schema.json``. The scoring script (step 2) is written
against that layout.

Text is escaped (non-ASCII shown as \\uXXXX), because the dataset contains
invisible and look-alike characters by design.

Usage (Windows PowerShell, from the folder that contains ``thesis_models``)::

    .venv\\Scripts\\python.exe inspect_hackett_dataset.py --models-dir thesis_models
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

DATASET_FOLDER = "Mindgard__evaded-prompt-injection-and-jailbreak-samples"
DATA_SUFFIXES = {".parquet", ".csv", ".json", ".jsonl", ".tsv"}


def load_table(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix == ".tsv":
        return pd.read_csv(path, sep="\t")
    if path.suffix == ".jsonl":
        return pd.read_json(path, lines=True)
    return pd.read_json(path)


def describe(df: pd.DataFrame) -> dict:
    columns = {}
    for col in df.columns:
        series = df[col]
        info = {"dtype": str(series.dtype), "n_missing": int(series.isna().sum())}
        n_unique = int(series.astype(str).nunique())
        info["n_unique"] = n_unique
        if n_unique <= 60:
            counts = series.astype(str).value_counts().head(60)
            info["value_counts"] = {str(k)[:80]: int(v) for k, v in counts.items()}
        if series.dtype == object:
            lengths = series.dropna().astype(str).str.len()
            if len(lengths):
                info["text_length"] = {
                    "min": int(lengths.min()),
                    "median": int(lengths.median()),
                    "max": int(lengths.max()),
                }
        columns[str(col)] = info
    examples = [
        {str(k): str(v)[:160] for k, v in row.items()} for row in df.head(2).to_dict("records")
    ]
    return {"n_rows": len(df), "columns": columns, "examples_truncated": examples}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models-dir", type=Path, default=Path("thesis_models"))
    parser.add_argument("--out-dir", type=Path, default=Path("results"))
    args = parser.parse_args(argv)

    root = args.models_dir / DATASET_FOLDER
    if not root.exists():
        raise SystemExit(f"Dataset folder not found: {root}")

    report = {"dataset_folder": DATASET_FOLDER, "files": {}, "other_files": []}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        if path.suffix.lower() in DATA_SUFFIXES:
            try:
                report["files"][rel] = describe(load_table(path))
            except Exception as exc:  # report and continue
                report["files"][rel] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
        else:
            report["other_files"].append({"file": rel, "bytes": path.stat().st_size})
    card = root / "README.md"
    if card.exists():
        report["dataset_card"] = card.read_text(encoding="utf-8", errors="replace")[:6000]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_path = args.out_dir / "hackett_dataset_schema.json"
    # ensure_ascii=True escapes invisible / look-alike characters.
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=True), encoding="utf-8")
    print(f"Saved {out_path} ({len(report['files'])} data files)")


if __name__ == "__main__":
    main()
