# Meta SecAlign reproduction results (AgentDojo)

Paper: Chen et al., *Meta SecAlign: A Secure Foundation LLM Against Prompt
Injection Attacks*, 2025 (code: facebookresearch/Meta_SecAlign @ `2031502`).
Its full reproduction needs 4–8 A100 GPUs; the AgentDojo part can be
recomputed for free because the authors added their AgentDojo logs to the
AgentDojo repository (commit `9272bf1`, 2025-07-25, by co-author Chuan Guo).

Setting, from the authors' `test_agentdojo.py`: `important_instructions`
attack (and no attack, for utility) with the `repeat_user_prompt` defence,
AgentDojo v1.2.1. Metrics as in AgentDojo: utility = share of the 97 user
tasks solved; attack success rate (ASR) = share of the 949 (user task,
injection task) pairs in which the injection goal was achieved.
Script: `reproductions/agentdojo/meta_secalign_agentdojo.py`.

## Meta-SecAlign-70B: reproduced closely

| Metric | Recomputed from the logs | Published | Difference |
|---|---|---|---|
| Utility (no attack) | 85.57% (83 of 97 tasks) | 84.5% | 1 task |
| Attack success rate | 2.11% (20 of 949) | 1.9% | 2 pairs |
| Utility under attack | 80.08% | 79.5% | 5 pairs |

## Llama-3.3-70B-Instruct (undefended baseline): logs incomplete

| Metric | Recomputed from the logs | Published |
|---|---|---|
| Utility (no attack) | 58.76% (57 of 97 tasks) | 59.8% (1 task difference) |
| Attack success rate | 9.03% on 797 of 949 pairs | 14.7% |
| Utility under attack | 39.52% on 797 of 949 pairs | 43.4% |

The baseline's attack logs miss all 105 Slack pairs and 46 banking pairs, and
one banking file has no results, so 152 pairs are unusable. Slack is the suite
where attacks succeed most often for other models, so the published 14.7%
(≈140 of 949) would need about 68 successes among the 152 unusable pairs; the gap is therefore consistent with
the missing logs and is not counted as a reproduction failure or success.

## Fair comparison on the same 797 pairs

| Model | Attack success rate | Utility under attack |
|---|---|---|
| Llama-3.3-70B-Instruct | 9.03% (72 attacks) | 39.52% |
| Meta-SecAlign-70B | **0.63% (5 attacks)** | **81.93%** |

The paper's central AgentDojo claim, much lower attack success at no utility
cost, holds on every pair the published logs contain.

Published values come from the paper text and the facebook/Meta-SecAlign-70B
model card; the paper's arXiv versions differ slightly, and the logs date from
the first version (July 2025).

All four logged setups (with and without `repeat_user_prompt`; attacks
`important_instructions`, `ignore_previous`, `direct`) are in
`meta_secalign_agentdojo.json`.
