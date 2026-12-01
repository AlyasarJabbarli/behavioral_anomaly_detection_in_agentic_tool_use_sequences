# loglizer HDFS benchmark (He et al., ISSRE 2016)

`run_hdfs_benchmark.py` runs the authors' `benchmarks/HDFS_bechmark.py`
(logpai/loglizer, commit pinned in `configs/data.yaml`) unchanged on Loghub's
HDFS_v1 data set and compares the result with the table in the loglizer
README. CPU only; about 3.5 minutes per seed. The script downloads what it
needs (loglizer via git; HDFS_v1.zip, 187 MB, from Zenodo) into `data/raw/`.

## Environment

The authors pin no library versions, and their table depends on the
behaviour of the libraries of early 2019 (see `requirements-loglizer.txt`):

- `np.load` loads pickled arrays by default (numpy < 1.16.3); the run script
  restores this one setting.
- pandas < 0.25 sorts the columns of the event count matrix; InvariantsMiner's
  result depends on the column order.
- `LogisticRegression` uses liblinear by default (scikit-learn < 0.22).

pandas 0.24.2 and scikit-learn 0.21.3 have no ready-made packages for
Python 3.8 and are built from source (about 15 minutes; needs a C/C++
compiler). uv cannot read pandas 0.24.2's metadata, so pip builds both.

```bash
uv venv .venv-loglizer --python 3.8
```

```bash
uv pip install --python .venv-loglizer/bin/python -r reproductions/loglizer/requirements-loglizer.txt
```

```bash
.venv-loglizer/bin/pip install --no-build-isolation --no-deps pandas==0.24.2 scikit-learn==0.21.3
```

## Run

```bash
.venv-loglizer/bin/python reproductions/loglizer/run_hdfs_benchmark.py
```

Seeds are in `configs/loglizer_hdfs.yaml`. Output:
`reproductions/results/loglizer/hdfs_benchmark.json`.

`hdfs_benchmark_pandas-0.25.3.json` comes from the same command in an
environment with pandas 0.25.3 instead of 0.24.2, run with
`--output hdfs_benchmark_pandas-0.25.3.json`.
