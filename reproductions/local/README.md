# Local reproduction runs (PIGuard, Hackett et al.)

These two reproductions need model files from Hugging Face, which the main
compute environment cannot reach. They run on a personal Windows computer
(CPU only) and write small result files to `results/`.

| Script | Paper | What it reproduces |
|---|---|---|
| `run_piguard_eval.py` | Li et al., *PIGuard*, ACL 2025 | The authors' own evaluation functions (`eval_hf.py`, commit `1b5751e`) on NotInject, BIPIA and WildGuard, for PIGuard and the ProtectAI v2 baseline (and Prompt Guard if downloaded) |
| `inspect_hackett_dataset.py` | Hackett et al., LLMSec 2025 | Step 1 of 2: describes the layout of the authors' released dataset of evaded prompts |
| `run_hackett_eval.py` | Hackett et al., LLMSec 2025 | Step 2 of 2: scores the released attacked prompts with the guard models and computes the paper's attack success rate (ASR) per technique, next to the paper's appendix values |

Not reproducible: PINT (not public), so the paper's *Benign*, *Malicious* and
*Average* columns can only be compared through their WildGuard and BIPIA
components; *Over-defense* (NotInject) is reproduced in full.

## Steps (Windows PowerShell)

Put the files of this folder next to the `thesis_models` folder created
by `download_models.py`, then open PowerShell in that folder.

1. Check the Python version; it must be 3.10, 3.11 or 3.12 (the pinned PyTorch
   has no build for 3.13). If needed, install 3.12 from python.org and use
   `py -3.12` instead of `python` in step 2.

   ```bash
   python --version
   ```

2. Create a separate environment for these runs:

   ```bash
   python -m venv .venv
   ```

3. Install the pinned packages (the PIGuard authors' versions):

   ```bash
   .venv\Scripts\python.exe -m pip install -r requirements-local.txt
   ```

4. Run the PIGuard evaluation (a few minutes per model on a laptop CPU):

   ```bash
   .venv\Scripts\python.exe run_piguard_eval.py --models-dir thesis_models
   ```

5. Describe the Hackett et al. dataset (a few seconds):

   ```bash
   .venv\Scripts\python.exe inspect_hackett_dataset.py --models-dir thesis_models
   ```

6. Score the Hackett et al. attacked prompts (about 30 minutes per model on a
   laptop CPU; if interrupted, run it again and it resumes from its cache). It
   also downloads the public `xTRam1/safe-guard-prompt-injection` dataset once,
   to tell prompt injections from jailbreaks:

   ```bash
   .venv\Scripts\python.exe run_hackett_eval.py --models-dir thesis_models
   ```

7. Zip the results and send them back:

   ```bash
   Compress-Archive -Path results -DestinationPath results.zip
   ```

`--models-dir` must point to the folder that directly contains
`leolee99__PIGuard`. The PIGuard model loads with `trust_remote_code=True`, as
in the authors' script, which runs the Python files shipped with that model.

## Outputs

- `results/piguard_<model>.json`: accuracies per test set, the paper's numbers
  for comparison, model weight hashes, library versions and runtime.
- `results/hackett_dataset_schema.json`: files, columns, row counts, category
  counts and two truncated examples (non-ASCII characters escaped).
- `results/hackett_<model>.json`: baseline detection on the unmodified prompts
  and ASR per technique (character injection, adversarial ML), split into
  prompt injections and jailbreaks, with the paper's values; no dataset text.
- `results/cache/`: per-text predictions used for resuming (can be deleted).
