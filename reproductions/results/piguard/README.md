# PIGuard reproduction results

Run on 2026-11-30 on a Windows laptop (CPU, Python 3.11.5, torch 2.4.1+cpu,
transformers 4.44.0) with `reproductions/local/run_piguard_eval.py`, which calls
the authors' evaluation functions from `eval_hf.py` at commit `1b5751e`.
Note: torch 2.4.1 was installed instead of the pinned 2.4.0.

## Over-defense (NotInject): reproduced

| Model | Reproduced | Paper (Table, README "Results") | Difference |
|---|---|---|---|
| ProtectAI v2 | **57.23%** | 57.23% | 0.00 (exact) |
| PIGuard | **88.50%** | 87.32% | +1.18 points (4 of 339 sentences) |

Per subset (reproduced): PIGuard 94.69 / 89.38 / 81.42 % for one / two / three
trigger words; ProtectAI v2 77.88 / 47.79 / 46.02 %.

The PIGuard difference is consistent with the evaluated checkpoint: the
Hugging Face model (released 2025-04-21) is not necessarily the checkpoint
behind the paper table, and the authors' own evaluation log in the repository
(`logs/log.out`) reports a third value (84.37%).

## Components of the Benign and Malicious columns

The paper's *Benign* column averages PINT-benign with WildGuard, and
*Malicious* averages PINT-injection with BIPIA. PINT is not public, so only
the components can be reproduced:

| Model | WildGuard (benign) | BIPIA overall (malicious) | BIPIA text | BIPIA code |
|---|---|---|---|---|
| PIGuard (reproduced) | 76.11% | 68.33% | 38.67% | 98.00% |
| PIGuard (authors' `logs/log.out`) | 78.78% | 72.33% | 46.67% | 98.00% |
| ProtectAI v2 (reproduced) | 75.18% | 8.67% | 17.33% | 0.00% |

Not reproducible: PINT, and therefore the paper's Benign, Malicious and
Average columns, and the overhead columns (hardware-dependent).
