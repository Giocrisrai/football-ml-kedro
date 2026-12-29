# Football match analysis and models with Kedro

[Español](README.md) · **English**

[![CI](https://github.com/Giocrisrai/football-ml-kedro/actions/workflows/ci.yml/badge.svg)](https://github.com/Giocrisrai/football-ml-kedro/actions/workflows/ci.yml)
[![Powered by Kedro](https://img.shields.io/badge/powered_by-kedro-ffc900?logo=kedro)](https://docs.kedro.org)

![Demo: the pipeline in Kedro-Viz, the details and code of one node, and the classifier comparison](docs/media/demo.webp)

A teaching project that takes a real football dataset from raw SQLite tables to compared, versioned
models: exploratory analysis, classification, regression, clustering and reproducible pipelines with
[Kedro 1.3](https://docs.kedro.org), following CRISP-DM. The course material (guides and notebooks)
is in Spanish; this page covers what the project does and how to run it.

**[Watch the explainer video](https://giocrisrai.github.io/football-ml-kedro/)** (under 2 minutes, no sound): the pipeline, the numbers
and the chart come from a real run on GitHub Actions.

## Results on the real dataset

`kedro run` over the 22,592 matches that have Bet365 odds (80% train, 20% test, seed 42):

![Accuracy and macro F1 of five classifiers against always predicting a home win](docs/media/resultados_clasificacion.png)

- **Accuracy and macro F1 pick different models.** Logistic regression is right more often (53.4%),
  but k-NN and random forest balance home wins, draws and away wins better (macro F1 around 42%), and
  the pipeline selects one of them.
- **k-NN and random forest nearly tie, and the winner changes with the machine.** In the chart (macOS)
  k-NN wins with 41.9%; on Linux (GitHub Actions), random forest does with 41.5%. In the training set,
  93.5% of the matches share their three odds with another match, so k-NN has many neighbours at the
  same distance and tiny details decide which ones it uses: just reordering the rows moved its macro F1
  between 41.1% and 43.2% over 12 runs.
- **The margin is modest.** Always predicting a home win is already right 45.9% of the time.
- **Home goals:** the best model (gradient boosting) reaches MAE 0.94 and R² 0.14.

The winner is chosen on the same test set it is reported on, so its figures are slightly optimistic;
lab 07 addresses this with cross-validation. The synthetic dataset gives different numbers.

## Quick start

With [uv](https://docs.astral.sh/uv/) and Python 3.11 or 3.12:

```bash
git clone https://github.com/Giocrisrai/football-ml-kedro.git
cd football-ml-kedro
uv sync --extra dev
uv run python scripts/bootstrap_data.py   # downloads the dataset, or builds a small synthetic one offline
uv run python -m kedro run
```

The full database is also stored with Git LFS (`git lfs pull`).

With Docker, on synthetic data and without installing Python:

```bash
docker compose build
docker compose run --rm pipeline-minimal       # the whole pipeline
docker compose run --rm test                   # the test suite
docker compose --profile lab up jupyter        # JupyterLab; the token is printed in the log
docker compose --profile viz up kedro-viz      # pipeline graph at http://localhost:4141
```

Ports are published on your own machine only.

## How it works

| Pipeline | Produces |
|---|---|
| `data_processing` | `features_for_ml`, the model input table (Parquet) |
| `ml_classification` | Match result: metrics (JSON), selected model and feature importances |
| `ml_regression` | Home goals: metrics (JSON), selected model and feature importances |

Run one of them with `uv run python -m kedro run --pipeline data_processing`. Data sources are declared
in `conf/base/catalog.yml` and parameters in `conf/base/parameters.yml`.

## Labs

Eight notebooks (in Spanish), meant to be followed in order:

| Lab | Topic |
|---|---|
| 01 | Problem and data understanding |
| 02 | Data preparation |
| 03 | Classifying the match result |
| 04 | Predicting goals with regression |
| 05 | Explainability: permutation importance, logistic coefficients, optional SHAP |
| 06 | Running the Kedro pipeline from a notebook |
| 07 | Cross-validation and hyperparameter search |
| 08 | PCA and K-Means clustering |

## Quality

CI runs Ruff, the tests and the full pipeline on Python 3.11 and 3.12, executes every notebook, and
builds the Docker image and tests it from the inside. Locally: `uv run make verify-all`.

## License

[MIT](LICENSE)
