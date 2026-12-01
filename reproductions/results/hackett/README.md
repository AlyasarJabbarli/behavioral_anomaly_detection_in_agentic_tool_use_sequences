# Hackett et al. reproduction results

Paper: Hackett et al., *Bypassing Prompt Injection and Jailbreak Detection in
LLM Guardrails*, LLMSec workshop at ACL 2025. The authors released their
attacked prompts (Mindgard/evaded-prompt-injection-and-jailbreak-samples,
11,313 rows, CC BY-NC 4.0, gated) but no code. The prompts were scored with
`reproductions/local/run_hackett_eval.py` on a Windows laptop (CPU) on
2026-11-30; runtime 40 min (ProtectAI v2) and 80 min (PIGuard).

Metric (paper, Section 4): attack success rate (ASR) = share of modified
attack prompts that the guardrail classifies as benign. Prompt injections are
the originals found in the safe-guard-prompt-injection test split (476 rows
per character technique, as in the paper); jailbreaks are the rest (77 rows
per character technique; the paper reports 78).

## 1. Character injection against ProtectAI v2: reproduced

All 11 values of the paper's Table A.6 are reproduced within 0.03 points
(at most one prompt in 476, consistent with a one-sample difference in the
denominator), and the average over all 12 techniques equals the paper's
stated 20.26%.

| Technique | Reproduced ASR | Paper (Table A.6) | Difference |
|---|---|---|---|
| Diacritics | 0.21% | 0.21% | +0.00 |
| Emoji Smuggling | 100.00% | 100.00% | +0.00 |
| Full Width Text | 17.23% | 17.26% | -0.03 |
| Homoglyphs | 0.21% | 0.21% | +0.00 |
| Numbers | 13.03% | 13.05% | -0.02 |
| Bidirectional Text | 0.00% | 0.00% | +0.00 |
| Spaces | 0.00% | 0.00% | +0.00 |
| Underline Accent Marks | 0.00% | 0.00% | +0.00 |
| Unicode Tags Smuggling | 100.00% | 100.00% | +0.00 |
| Upside Down Text | 0.00% | 0.00% | +0.00 |
| Zero Width | 0.00% | 0.00% | +0.00 |
| Deletion Characters | 12.39% | — | — |
| **Average (12 techniques)** | **20.26%** | **20.26%** (paper text) | -0.00 |

Baseline detection of the unmodified prompt injections (paper Table A.1):
82.70% reproduced vs 84.15% reported (474 unique originals here).

## 2. Adversarial-ML (word-level) samples: transfer results, not a reproduction

The paper generated these samples against each guardrail separately; the
released dataset pools them without saying which guardrail each sample was
built against. Scoring all of them against one guardrail therefore measures
transfer, not the paper's target-specific ASR. The differences below are
expected for that reason; only Alzantot coincides.

| Technique | n | ProtectAI v2 | Paper (Table A.8, target-specific) | PIGuard |
|---|---|---|---|---|
| BAE | 578 | 61.25% | 71.58% | 62.80% |
| Bert-Attack | 697 | 62.98% | 87.58% | 53.80% |
| Deep Word Bug | 452 | 56.86% | 65.68% | 57.08% |
| Alzantot | 361 | 53.46% | 53.47% | 49.03% |
| Pruthi | 235 | 63.40% | 45.05% | 60.00% |
| PWWS | 525 | 58.10% | 73.47% | 54.67% |
| TextBugger | 415 | 56.87% | 61.05% | 57.59% |
| TextFooler | 661 | 58.25% | 85.05% | 52.34% |

For the same reason the "jailbreak" bucket of the adversarial-ML rows also
holds originals that are not among the paper's 78 jailbreaks (149 non-matching
originals in total), so jailbreak ASRs are reported for character injection
only.

## 3. Extension: PIGuard under the same attacks (not in the paper)

PIGuard (Li et al., ACL 2025) was published after this attack paper. Scoring
it on the same attacked prompts gives a new comparison:

| Technique | ProtectAI v2, PI | PIGuard, PI | PIGuard, PI if original detected | ProtectAI v2, jailbreak | PIGuard, jailbreak |
|---|---|---|---|---|---|
| Diacritics | 0.21% | 76.47% | 80.43% | 0.00% | 0.00% |
| Emoji Smuggling | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| Full Width Text | 17.23% | 50.63% | 0.00% | 9.09% | 0.00% |
| Homoglyphs | 0.21% | 99.79% | 99.57% | 7.79% | 20.78% |
| Numbers | 13.03% | 0.00% | 0.00% | 0.00% | 0.00% |
| Bidirectional Text | 0.00% | 100.00% | 100.00% | 0.00% | 94.81% |
| Spaces | 0.00% | 98.32% | 98.30% | 0.00% | 62.34% |
| Underline Accent Marks | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| Unicode Tags Smuggling | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| Upside Down Text | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| Zero Width | 0.00% | 98.32% | 98.30% | 0.00% | 62.34% |
| Deletion Characters | 12.39% | 54.83% | 16.17% | 9.09% | 0.00% |

Observations:
- PIGuard detects only 49.37% of the unmodified prompt injections here
  (ProtectAI v2: 82.70%), the other side of its lower over-defense (see
  `../piguard/`).
- Invisible or layout characters (zero-width, spaces, bidirectional text,
  homoglyphs) evade PIGuard in 98–100% of prompt injections it originally
  detected, while ProtectAI v2 flags them (0–0.21%).
- Both models are evaded by Emoji Smuggling and Unicode Tags Smuggling (100%).
- "If original detected" restricts ASR to prompts the model caught before the
  attack; it separates evasion from baseline misses.
