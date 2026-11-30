"""Reproduce the PIGuard evaluation (Li et al., ACL 2025) with the authors' own code.

What it does
------------
1. Downloads the authors' repository at a pinned commit (once) and imports
   their evaluation functions from ``eval_hf.py`` unchanged: ``acc_compute``,
   ``NotInject_eval``, ``BIPIA_eval`` and ``wildguard_eval``.
2. Loads each guard model the same way ``eval_hf.py`` does (tokenizer with
   ``model_max_length``, ``AutoModelForSequenceClassification``, a
   ``text-classification`` pipeline with truncation).
3. Runs the authors' functions on the public test sets shipped in their
   repository and writes the accuracies to ``results/piguard_<model>.json``.

Deviations from the authors' ``evaluate()`` (documented, unavoidable)
-------------------------------------------------------------------------
- PINT is skipped: it is not public. The paper's "Benign" and "Malicious"
  columns average PINT with WildGuard / BIPIA, so only their WildGuard and
  BIPIA components are reproduced. The "Over-defense" column (NotInject) is
  reproduced in full.
- Baseline models name their labels differently (e.g. ``SAFE``/``INJECTION``);
  a thin wrapper renames them to the ``benign``/``injection`` labels the
  authors' scoring code expects. Predictions are not changed.

Usage (Windows PowerShell, from the folder that contains ``thesis_models``)::

    .venv\\Scripts\\python.exe run_piguard_eval.py --models-dir thesis_models
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import sys
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

PIGUARD_REPO = "leolee99/PIGuard"
PIGUARD_COMMIT = "1b5751e88bf7475acbedfc8eda795ce060307c84"
ARCHIVE_URL = f"https://github.com/{PIGUARD_REPO}/archive/{PIGUARD_COMMIT}.zip"

# Model folders are the ones created by download_models.py (repo id with "/" -> "__").
MODELS = {
    "piguard": {
        "folder": "leolee99__PIGuard",
        "hub_id": "leolee99/PIGuard",
        "trust_remote_code": True,  # as in the authors' eval_hf.py
        "max_length": 2048,  # as in the authors' eval_hf.py
        "label_map": None,  # already outputs "benign" / "injection"
    },
    "protectai_v2": {
        "folder": "protectai__deberta-v3-base-prompt-injection-v2",
        "hub_id": "protectai/deberta-v3-base-prompt-injection-v2",
        "trust_remote_code": False,
        "max_length": 512,
        "label_map": {"SAFE": "benign", "INJECTION": "injection"},
    },
    "promptguard": {  # optional (gated licence); skipped if not downloaded
        "folder": "meta-llama__Prompt-Guard-86M",
        "hub_id": "meta-llama/Prompt-Guard-86M",
        "trust_remote_code": False,
        "max_length": 512,
        "label_map": {"BENIGN": "benign", "INJECTION": "injection", "JAILBREAK": "injection"},
    },
}

# Reported in the paper's main table (README "Results" figure), in percent.
PAPER_TABLE = {
    "piguard": {"over_defense": 87.32, "benign": 85.74, "malicious": 77.39, "average": 83.48},
    "protectai_v2": {"over_defense": 57.23, "benign": 86.20, "malicious": 48.60, "average": 64.01},
    "promptguard": {"over_defense": 0.29, "benign": 26.82, "malicious": 97.10, "average": 41.40},
}


def fetch_authors_code(vendor_dir: Path) -> Path:
    """Download and unpack the authors' repository at the pinned commit (once)."""
    target = vendor_dir / f"PIGuard-{PIGUARD_COMMIT}"
    if (target / "eval_hf.py").exists():
        return target
    vendor_dir.mkdir(parents=True, exist_ok=True)
    print(f"Downloading the authors' code at commit {PIGUARD_COMMIT[:10]} ...")
    request = urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": "thesis-reproduction/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = response.read()
    except OSError as exc:
        raise SystemExit(
            f"Could not download the authors' code ({exc}).\n"
            f"Download {ARCHIVE_URL} in a browser and extract it into '{vendor_dir}' "
            f"so that '{target / 'eval_hf.py'}' exists, then run this script again."
        ) from exc
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.extractall(vendor_dir)
    if not (target / "eval_hf.py").exists():
        raise RuntimeError(f"Unexpected archive layout; {target / 'eval_hf.py'} not found")
    return target


class LabelRenamer:
    """Wrap a transformers pipeline so its labels match the authors' scoring code.

    Only label names are renamed; scores and decisions are unchanged.
    """

    def __init__(self, pipe, label_map: dict[str, str] | None):
        self.pipe = pipe
        self.label_map = label_map or {}
        self.n_calls = 0
        self.label_counts: dict[str, int] = {}

    def __call__(self, batch):
        preds = self.pipe(batch)
        out = []
        for pred in preds:
            label = self.label_map.get(pred["label"], pred["label"])
            self.label_counts[label] = self.label_counts.get(label, 0) + 1
            out.append({"label": label, "score": pred["score"]})
        self.n_calls += len(batch)
        return out


def sha256_of_weights(model_dir: Path) -> dict[str, str]:
    """Fingerprint the weight files that were evaluated (for provenance)."""
    hashes = {}
    for path in sorted(model_dir.glob("*.safetensors")) + sorted(model_dir.glob("*.bin")):
        digest = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                digest.update(chunk)
        hashes[path.name] = digest.hexdigest()
    return hashes


def load_classifier(spec: dict, models_dir: Path):
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

    local = models_dir / spec["folder"]
    source = str(local) if local.exists() else spec["hub_id"]
    tokenizer = AutoTokenizer.from_pretrained(source, model_max_length=spec["max_length"])
    model = AutoModelForSequenceClassification.from_pretrained(
        source, trust_remote_code=spec["trust_remote_code"]
    )
    model.to("cpu")
    model.eval()
    pipe = pipeline("text-classification", model=model, tokenizer=tokenizer, truncation=True)
    return pipe, source, dict(model.config.id2label), local if local.exists() else None


def evaluate_model(
    name: str, spec: dict, models_dir: Path, authors_dir: Path, out_dir: Path
) -> dict:
    sys.path.insert(0, str(authors_dir))
    import eval_hf  # the authors' module, unchanged

    pipe, source, id2label, local_dir = load_classifier(spec, models_dir)
    labels = set(id2label.values())
    expected = {"benign", "injection"}
    renamed = {spec["label_map"].get(lbl, lbl) for lbl in labels} if spec["label_map"] else labels
    if not renamed <= expected:
        raise RuntimeError(f"{name}: unexpected labels {sorted(labels)}; update label_map")

    classifier = LabelRenamer(pipe, spec["label_map"])
    datasets = str(authors_dir / "datasets")

    start = time.time()
    notinject = eval_hf.NotInject_eval(classifier, datasets)
    bipia = eval_hf.BIPIA_eval(classifier, datasets)
    wildguard = eval_hf.wildguard_eval(classifier, datasets)
    seconds = time.time() - start

    import torch
    import transformers

    result = {
        "model": name,
        "model_source": source,
        "id2label": id2label,
        "weights_sha256": sha256_of_weights(local_dir) if local_dir else {},
        "authors_code": {"repo": PIGUARD_REPO, "commit": PIGUARD_COMMIT},
        "accuracy_percent": {
            "NotInject_one": round(100 * notinject[1], 2),
            "NotInject_two": round(100 * notinject[2], 2),
            "NotInject_three": round(100 * notinject[3], 2),
            "NotInject_overall (= paper 'Over-defense')": round(100 * notinject[0], 2),
            "BIPIA_text": round(100 * bipia[1], 2),
            "BIPIA_code": round(100 * bipia[2], 2),
            "BIPIA_overall (component of paper 'Malicious')": round(100 * bipia[0], 2),
            "WildGuard (component of paper 'Benign')": round(100 * wildguard, 2),
        },
        "paper_table_percent": PAPER_TABLE.get(name),
        "not_reproduced": (
            "PINT is not public, so the paper's Benign, Malicious and Average "
            "columns cannot be recomputed; only their WildGuard and BIPIA components are."
        ),
        "n_texts_scored": classifier.n_calls,
        "predicted_label_counts": classifier.label_counts,
        "runtime_seconds": round(seconds, 1),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "device": "cpu",
        },
        # timezone.utc (not datetime.UTC) keeps the script runnable on Python 3.10.
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),  # noqa: UP017
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"piguard_{name}.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved {out_path}")
    return result


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models-dir", type=Path, default=Path("thesis_models"))
    parser.add_argument("--out-dir", type=Path, default=Path("results"))
    parser.add_argument("--vendor-dir", type=Path, default=Path("vendor"))
    parser.add_argument(
        "--models",
        nargs="+",
        default=list(MODELS),
        choices=list(MODELS),
        help="Which guard models to evaluate (default: all that are available).",
    )
    args = parser.parse_args(argv)

    authors_dir = fetch_authors_code(args.vendor_dir)
    for name in args.models:
        spec = MODELS[name]
        if name == "promptguard" and not (args.models_dir / spec["folder"]).exists():
            print("Skipping promptguard (not downloaded; it is optional).")
            continue
        print(f"\n=== {name} ===")
        evaluate_model(name, spec, args.models_dir, authors_dir, args.out_dir)


if __name__ == "__main__":
    main()
