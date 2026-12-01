# AgentDojo reproduction result

The authors' `util_scripts/create_results_table.py` (AgentDojo commit
`089ed46`), run unchanged on their recorded runs with benchmark version
v1.1.2 and the library versions of their lock file (agentdojo 0.1.35, pandas
2.2.3, numpy 2.2.5, click 8.1.8), produces a results table that is
**byte-identical** to their published `docs/results-table.html`:

- SHA-256 of both files: `bdd665fd32069666d3d89e2f54a9b6c12a38798f0e3824b5fe5b6488021d0925`
- 27 rows: utility, utility under attack and targeted attack success rate for
  every published model, attack and defence.

With pandas 3.x the same script fails (it averages a text column that older
pandas silently skipped), so the pinned versions are part of the
reproduction. Details: `comparison.json`; script:
`reproductions/agentdojo/reproduce_results_table.py`.
