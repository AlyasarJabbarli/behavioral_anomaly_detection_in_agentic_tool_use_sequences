# loglizer reproduction results (He et al., ISSRE 2016)

Paper: He et al., *Experience Report: System Log Analysis for Anomaly
Detection*, ISSRE 2016; code: logpai/loglizer @ `ac67f97`. The loglizer
README publishes an HDFS table and says it is reproduced by running
`benchmarks/HDFS_bechmark.py` on the full HDFS data set. That script was run
unchanged (`reproductions/loglizer/run_hdfs_benchmark.py`) on Loghub's
HDFS_v1 `HDFS.npz` (575,061 block sessions, 16,838 anomalies; class-balanced
50/50 split, test set 287,531 sessions), CPU only, about 3.5 minutes per seed.

The authors' script shuffles the training set without a seed, and LR, SVM
and DecisionTree draw from numpy's global random generator, so the benchmark
was repeated with five seeds (0–4).

## Result: reproduced (library versions of early 2019)

Python 3.8, numpy 1.17.5, scipy 1.3.3, pandas 0.24.2, scikit-learn 0.21.3.
Test-set precision / recall / F1; reproduced values are the mean over the
five seeds, with the F1 range.

| Model (README name) | Published | Reproduced (mean) | F1 over seeds | Verdict |
|---|---|---|---|---|
| PCA | 0.975 / 0.635 / 0.769 | 0.975 / 0.635 / 0.769 | 0.769 – 0.769 | exact, every seed |
| Invariants Mining | 0.888 / 0.945 / 0.915 | 0.888 / 0.945 / 0.915 | 0.915 – 0.915 | exact, every seed |
| Clustering (LogClustering) | 1.000 / 0.720 / 0.837 | 1.000 / 0.720 / 0.837 | 0.837 – 0.838 | exact on 4 of 5 seeds |
| Isolation Forest | 0.830 / 0.776 / 0.802 | 0.830 / 0.776 / 0.802 | 0.802 – 0.802 | exact, every seed |
| Decision Tree | 0.998 / 0.998 / 0.998 | 0.998 / 0.998 / 0.998 | 0.998 – 0.998 | exact, every seed |
| LR | 0.955 / 0.911 / 0.933 | 0.955 / 0.910 / 0.932 | 0.931 – 0.933 | within 0.002; seed 2 gives 0.955 / 0.912 / 0.933 |
| SVM | 0.959 / 0.970 / 0.965 | 0.959 / 0.917 / 0.938 | 0.922 – 0.965 | published value = seed 0 (0.959 / 0.970 / 0.965); recall depends on the training order |
| LOF | 0.967 / 0.561 / 0.710 | – | – | not implemented in loglizer, cannot be run |
| One-Class SVM | 0.995 / 0.222 / 0.363 | – | – | not implemented in loglizer, cannot be run |

All 7 models the script runs are reproduced: 5 exactly (4 on every seed,
Clustering on 4 of 5), LR within 0.002, and SVM's published numbers occur
exactly on one of the five seeds.
SVM is the only model sensitive to the order of the training data: its
liblinear solver visits samples in a random order and stops at a loose
tolerance (`tol=0.1`), so its recall ranges from 0.887 to 0.970. The README
table gives one value per model, without seeds or ranges.

## Why the library versions matter

The authors pin no versions (`requirements.txt`: "sklearn, pandas"). With
current versions the script does not run (numpy ≥ 1.16.3 refuses to load the
pickled `HDFS.npz`; the run script restores the old default
`allow_pickle=True`, nothing else). With pandas 0.25.3 instead of 0.24.2, all
else equal (`hdfs_benchmark_pandas-0.25.3.json`):

| Model | Published F1 | pandas 0.24.2 | pandas 0.25.3 |
|---|---|---|---|
| Invariants Mining | 0.915 | 0.915 (P 0.888, R 0.945) | 0.943 (P 0.893, R 1.000) |
| Isolation Forest | 0.802 | 0.802 on every seed | 0.758 – 0.799 |
| PCA, Clustering, Decision Tree, LR, SVM | – | – | same as with pandas 0.24.2, within seed variation |

Cause: pandas 0.25.0 changed `DataFrame(list of dicts)` to keep the insertion
order of the columns instead of sorting them (pandas release notes,
"Column order is preserved when passing a list of dicts to DataFrame", GH
27309). loglizer builds its event count matrix that way, so with pandas ≥ 0.25
the column order follows the (shuffled) training data. Invariants Mining
searches column combinations in column order and stops after a fixed number
of invariants, so it keeps different invariants; Isolation Forest picks
features by position, so its trees change. Sorting the columns by hand under
pandas 0.25.3 gives 0.888 / 0.945 / 0.915 for Invariants Mining again
(checked on seeds 0 and 1). PCA, a rotation-invariant method, is unaffected.

Other checks:
- The feature extractor's default changed from `oov=True` to `oov=False` on
  2019-03-05, after the Invariants Mining row was published (2019-02-26). It
  does not change the result: no test session contains an event unseen in
  training, so the extra column stays zero (same 0.893 / 1.000 / 0.943 under
  pandas 0.25.3 with either setting).
- Table rows were added between 2019-02-26 (LR, Decision Tree, SVM, PCA,
  Invariants Mining) and 2019-04-26 (LOF, One-Class SVM; no code for these
  two appears anywhere in the repository's history). Later code changes that
  touch this benchmark: the `oov` default (above); shuffling of the training
  set, added 2019-03-19 (before, anomalies came first), whose effect the five
  seeds measure (only SVM, and Clustering in the third decimal, depend on the
  order); and the removal of `IsolationForest(behaviour='new')`, which gives
  the same predictions.

## Comparison with the paper itself (context only)

The ISSRE 2016 paper reports HDFS results as bar charts with value labels, in
a different setting: supervised methods trained on the first 80% of the
sessions and tested on the remaining 20%, and Log Clustering run on a
subset of HDFS (too slow on all of it). Its values are therefore not the
reproduction target, but they agree with the toolkit's results in ranking and
size:

| Method | Paper, precision / recall / F-measure | Source |
|---|---|---|
| Logistic Regression | 0.95 / 1.00 / 0.98 | Fig. 5(b), testing |
| Decision Tree | 1.00 / 0.99 / 1.00 | Fig. 5(b), testing |
| SVM | 0.95 / 1.00 / 0.98 | Fig. 5(b), testing |
| Log Clustering | 0.87 / 0.74 / 0.80 | Fig. 9(a) |
| Invariants Mining | 0.88 / 0.95 / 0.91 | Fig. 9(a) |
| PCA | 0.98 / 0.67 / 0.79 | Fig. 9(a) |

Files: `hdfs_benchmark.json` (pandas 0.24.2: per-seed train and test results,
environment, comparison), `hdfs_benchmark_pandas-0.25.3.json` (same with
pandas 0.25.3).
