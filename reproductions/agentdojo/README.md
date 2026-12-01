# AgentDojo-based reproductions

Both run on the AgentDojo recorded runs downloaded by `trace-ad-download`
(`data/raw/agentdojo`, commit pinned in `configs/data.yaml`). CPU only, a few
seconds each.

| Script | Paper | What it reproduces |
|---|---|---|
| `reproduce_results_table.py` | Debenedetti et al., *AgentDojo*, NeurIPS 2024 | Runs the authors' `util_scripts/create_results_table.py` unchanged and checks its output against their published `docs/results-table.html` |
| `meta_secalign_agentdojo.py` | Chen et al., *Meta SecAlign*, 2025 | Recomputes utility and attack success rate from the authors' AgentDojo logs, in the paper's setting |

## AgentDojo results table

The authors' script needs the library versions of their lock file (pandas
2.2.3); with pandas 3.x it fails. Create a separate environment:

```bash
uv venv .venv-agentdojo --python 3.12
```

```bash
uv pip install --python .venv-agentdojo/bin/python -r reproductions/agentdojo/requirements-agentdojo.txt
```

```bash
.venv-agentdojo/bin/python reproductions/agentdojo/reproduce_results_table.py
```

Output: `reproductions/results/agentdojo/comparison.json`.

## Meta SecAlign on AgentDojo

Standard library only; the project environment is enough:

```bash
.venv/bin/python reproductions/agentdojo/meta_secalign_agentdojo.py
```

Output: `reproductions/results/meta_secalign/meta_secalign_agentdojo.json`.
