# WAAM-AI Geometry Prediction & Process Tuning

This repository contains a Streamlit research demonstrator for WAAM bead-geometry prediction and exploratory process tuning.

## Status

- Process inputs and target fields are implemented.
- Input validation is implemented.
- Experimental model loading checks artifact metadata and the feature schema.
- Experimental height/width models are available for educational predictions with visible provisional-target and validation warnings.
- Automatic production recommendations remain disabled; exploratory search is separately gated as research-only.
- Geometry comparison and placeholders are implemented.
- No prediction is generated from placeholder or invented values.
- ANSYS data and interpass temperature are not used.

## Project layout

- `app.py`: Streamlit entry point
- `assets/dashboard.css`: dashboard theme, layout, and narrow-screen styling
- `waam_ai/config.py`: YAML configuration loader
- `waam_ai/validation.py`: process and target validation
- `waam_ai/model_loader.py`: safe model artifact loading interface
- `waam_ai/prediction.py`: two-output prediction adapter
- `waam_ai/comparison.py`: target comparison logic
- `waam_ai/recommendation.py`: constrained parameter-search architecture
- `waam_ai/visualization.py`: chart placeholder and target comparison
- `waam_ai/tuning.py`: research-only search over observed training configurations
- `config/app.yaml`: process input metadata, deployment defaults, observed ranges, and tolerances
- `prepare_waam_data.py`: Stage 2 dataset reconciliation
- `data/processed/`: local-only derived Stage 2 datasets (excluded from deployment)
- `tests/`: automated foundation tests

## Setup

Create an environment and install dependencies:

```powers
python -m pip install -r requirements.txt
```

Run the application:

```powers
streamlit run app.py
```

## Streamlit Community Cloud

Deploy the repository root with `app.py` as the entry point. The public deployment includes the trained model artifacts, model metadata, and aggregate model-comparison metrics, but excludes raw and processed experimental data. Geometry predictions remain available; exploratory candidate search requires the authorized local `data/processed/combined_height_width.csv` and is unavailable when that private file is absent.

No Streamlit secrets are required for the current application. Do not upload `.env` files, `.streamlit/secrets.toml`, raw experimental workbooks, ANSYS data, or processed row-level datasets.

Run tests locally (some dataset tests require the excluded processed data):

```powers
python -m pytest -q
```

## Model integration boundary

Each target-specific model artifact exposes `predict(features)` and returns one scalar prediction per input row. The feature frame column order is:

1. `Voltage`
2. `Wire Feed Speed`
3. `Travel Speed (mm/min)`
4. `CTWD (mm)`

The model-loading interface accepts a joblib/pickle-compatible artifact. Loading an artifact does not claim it is validated. Before enabling a model in deployment:

- confirm the bead-height and bead-width target definitions;
- train and evaluate using process-group-held-out partitions;
- verify the feature schema and units;
- add model metadata and versioning;
- perform held-out performance review;
- add an explicit validated-model status gate.

The current height and width artifacts are separate experimental Random Forest models. The app verifies the shared feature schema and keeps both models in research-only status.

## Derived data

The processed datasets remain structurally prepared but are not scientifically validated for final model training until the target-aggregation assumptions are confirmed. No source Excel or PDF file is modified by this application.

## Stage 3B provisional models

Reproducible training is implemented in `train_models.py`.

Run:

```powers
python train_models.py
```

Results are written to `data/model_results/`, and provisional height/width Random Forest artifacts and JSON metadata are written to `models/`. These artifacts are research outputs only:

- target definitions remain provisional;
- no model is physically validated;
- no external validation was performed;
- the Streamlit app loads them only as experimental models, not as physically validated predictors.
- production recommendations and equipment integration remain disabled.

## Stage 4 experimental integration

The Streamlit app displays one of three model states:

1. `NO TRAINED MODEL AVAILABLE`
2. `EXPERIMENTAL MODEL LOADED`
3. `VALIDATED MODEL AVAILABLE`

The Stage 3B Random Forest pair is loaded only as `EXPERIMENTAL MODEL LOADED`. It enables educational predictions with warnings but does not enable production recommendations.

## Stage 5 exploratory process tuning

The **Exploratory Process Tuning — Research Mode** section evaluates only observed process configurations from the 88-row training partition. Users can set target geometry, tolerances, relative objective weights, and optional maximum changes from the current input. The app ranks candidates using the experimental models, displays the current setting and prediction deviations, and supports CSV export.

This feature is strictly educational: candidate values are model estimates, not measured bead geometry or verified manufacturing settings. Held-out MAE/RMSE are shown as limitations, not guaranteed error bounds. Model targets remain provisional, no external validation has been performed, and production recommendations and equipment integration remain disabled. See `EXPLORATORY_TUNING_REPORT.md` for the method, support heuristic, user workflow, tests, and remaining validation requirements.

## Stage 6 dashboard and software validation

The dashboard uses a responsive WAAM-AI visual system with separate **Geometry prediction**, **Exploratory tuning**, and **Model & limitations** sections. Process inputs and geometry targets remain accessible in the prediction view; prediction metrics, signed deviations, tolerance indicators, grouped target/prediction plots, candidate ranking, and CSV export are retained. The model-status disclosure and research-only boundaries remain visible.

The browser layout was exercised at 1440 px desktop width and 620 px/390 px narrow widths. Automated tests cover displayed predictions, target and tolerance updates, flexible process inputs, repeatable candidate ranking, and CSV export. Run `python -m pytest -q` for the complete suite when the private processed dataset is available, and `streamlit run app.py` to launch the dashboard.
