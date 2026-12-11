# WAAM-AI End-to-End Functional Verification

**Verification date:** 2026-12-10  
**Scope:** Functional verification of the existing application before publication. No model was retrained or replaced, and no original workbook, processed dataset, evaluation metric, or model artifact was modified.

## Executive summary

The saved Random Forest models reproduce the baseline predictions, input updates, target/tolerance comparisons, research-only candidate ranking, and CSV export. The complete source-workspace pytest suite passed: **34 passed in 18.30 seconds**. The live Streamlit app returned `ok` on port 8503. Browser checks at 1440×1000 and 390×844 found no horizontal overflow or Streamlit exceptions.

**Public deployment is not ready.** The current Streamlit configuration disables CORS, the missing private candidate-data message exposes a local filesystem path, and the process/target validation helpers accept NaN. The packaged submission intentionally omits the private candidate data, so exploratory search is unavailable until an authorized local copy is supplied.

## Verification environment

- Python 3.14.2; Streamlit 1.68.0; pandas 2.3.3; NumPy 2.5.5; scikit-learn 1.9.1; Matplotlib 3.11.2.
- `python -m pip check`: **No broken requirements found.**
- Root requirements accept Streamlit `>=1.40,<2`; installed 1.68.0 is within that range.
- `http://localhost:8503/_stcore/health` returned `ok`.
- Browser at 1440×1000: document/body width 1440px; no exceptions. At 390×844: document/body width 390px; responsive inputs stacked vertically; no exceptions.
- Configured process bounds tested at both endpoints: Voltage 12–24 V, Wire Feed Speed 75–400 in/min (inferred; source unit not reported), Travel Speed 75–450 mm/min, CTWD 9.5–20.5 mm. All eight endpoint cases were accepted and yielded finite model outputs.

## Software functional verification

| Test ID | Feature | Inputs | Expected Result | Actual Result | Pass/Fail | Evidence |
|---|---|---|---|---|---|---|
| E2E-01 | Baseline prediction | 18.00 V; WFS 237.50; travel 262.50 mm/min; CTWD 15.00 mm; targets 4.00/5.00 mm; tolerances ±0.25 mm | Direct saved-model inference matches displayed predictions and signed deviations | Height **4.309414985700889 mm**; deviation **+0.3094149857008892 mm**. Width **4.728136410906681 mm**; deviation **−0.27186358909331876 mm**. UI displays 4.309/4.728 and +0.309/−0.272 mm. | Pass | Direct `model.predict()` using metadata feature order; UI baseline |
| E2E-02 | Input sensitivity | Change one input at a time from baseline: Voltage 18.5; WFS 242.5; travel 267.5; CTWD 15.5 | Updated UI predictions match direct inference; a tree model need not change for every input perturbation | Rounded height/width: voltage **4.309/4.728** (unchanged); WFS **4.303/4.736**; travel **4.309/4.728** (unchanged); CTWD **4.325/4.738**. | Pass | Browser inputs and direct saved-model inference |
| E2E-03 | Target/tolerance logic | Targets 4.2/4.8 mm, then height tolerance ±0.1 mm; direct cases above, below, inside, and exactly on ±0.25 mm boundary | Signed deviations update with targets; equality at tolerance boundary is accepted; model outputs do not change | Deviations **+0.109/−0.072 mm**, both within ±0.25 mm. With height tolerance ±0.1 mm, height is above band while width remains within. Exact boundary cases are accepted (`abs(deviation) <= tolerance`). | Pass | Browser comparison and `waam_ai/comparison.py` boundary checks |
| E2E-04 | Exploratory candidate search | Targets 4.0/5.0 mm; tolerances ±0.25 mm; equal weights; no maximum-adjustment caps; baseline current inputs | Enumerate eligible observed training configurations only; exclude held-out groups; rank by source scoring rules | 127 paired rows split into 88 training and 39 held-out rows. The split has **26 training process groups and 9 held-out groups, with zero overlap**. Search enumerated 26 unique training configurations. Rank 1 reproduced at **15 V, WFS 225, travel 150 mm/min, CTWD 12 mm**; backed by 3 training observations and none held out. Predictions **3.853168276643992/4.978072996995469 mm**; score **0.3375174527210767**. | Pass | `waam_ai/tuning.py`; training/held-out partition checks; live search |
| E2E-04b | Adjustment constraints | Direct search with caps: Voltage 2.0 V; WFS 62.5; travel 137.5 mm/min; CTWD 1.0 mm | Retain only eligible observed settings within every cap and rank them using the same scoring rule | One setting remained: **16 V, WFS 175, travel 125 mm/min, CTWD 16 mm**, score **2.023367549994507**; all four deltas satisfy their caps. The UI's default caps (20% of each training span) produce no eligible candidate for the baseline; the search layer reports that case with an explicit no-candidate error. | Pass | Direct `search_observed_process_settings()` checks and app error-handling path |
| E2E-05 | CSV export | Download current ranked search results | Correct headers, ordered candidates, no fabricated or held-out settings | Downloaded `waam_exploratory_tuning_results.csv`: **26 rows × 21 columns**; ranks 1–26 in order; no duplicate settings; all settings match training configurations, with no held-out overlap. Values and scores agree with the live search. | Pass | Browser download opened and checked against `data/processed/combined_height_width.csv` and saved models |
| E2E-06a | Invalid inputs, supported bounds, and missing model | All four inputs at minimum and maximum; out-of-range Voltage 100; model loader pointed at absent model directory | Bounds are valid and finite; out-of-range input is rejected; unavailable models produce a safe non-prediction state | All eight bound cases were accepted with finite predictions. AppTest confirms the out-of-range Voltage entry remains bounded. Missing-model loader returned `NO_TRAINED_MODEL` with a generic unavailable message. | Pass | Runtime boundary check; `tests/test_experimental_models.py::test_streamlit_rejects_out_of_range_process_input`; `waam_ai/experimental_models.py` |
| E2E-06b | Missing private candidate data | Run packaged app without `data/processed/combined_height_width.csv` | App remains usable, search is disabled clearly, and no internal filesystem details are exposed | No uncaught exception; prediction view remains available and tuning reports unavailable data. The error text includes the local absolute file path. | **Fail** | Streamlit `AppTest` against `submission/app.py`; `app.py` tuning-data error handling |
| E2E-06c | Non-finite invalid inputs | Call process and target validators with NaN | Reject non-finite values | `validate_process_parameters(...)` and `validate_target(...)` both returned valid for NaN. A Streamlit number-input attempt did not alter the displayed baseline, but the pure validation API does not enforce finiteness. | **Fail** | Direct runtime call to `waam_ai/validation.py` |
| E2E-07 | Automated tests and runtime | `python -m pytest -q`; dependency and health checks | Full suite passes; runtime dependencies resolve; app responds | **34 passed in 18.30s**; pip check clean; Streamlit 1.68.0 is within declared range; port 8503 health returned `ok`. | Pass | Command output and live health endpoint |
| E2E-08 | Browser viewport usability | Live app at 1440×1000 and 390×844 | Dashboard remains usable without horizontal overflow or app exceptions | At both widths document/body width matched viewport width; zero Streamlit exceptions. At 390px, the four process inputs stack responsively. | Pass | Live browser viewport measurements |
| E2E-09 | Public configuration and publication controls | Inspect Streamlit config and workspace controls | CORS is not disabled and the exact intended publication contents are auditable | `.streamlit/config.toml` sets `enableCORS = false`; Streamlit warns that cross-origin access is unrestricted. No root Git repository or `.gitignore` exists, so intended GitHub contents cannot be verified; the workspace contains the original data folders. | **Fail — release gate** | `.streamlit/config.toml`; workspace root inspection |

### CSV headers

The exported file contains these 21 headers:

```text
rank, Voltage, Wire Feed Speed, Travel Speed (mm/min), CTWD, training_observation_count,
predicted_height_mm, predicted_width_mm, height_deviation_mm, width_deviation_mm,
normalized_height_error, normalized_width_error, combined_objective_score,
height_within_tolerance, width_within_tolerance, both_within_tolerance,
tolerance_status, distance_from_current, support_status, nearest_support_distance,
ranking_reason
```

The score is the weighted mean of absolute target deviations normalized by their positive tolerances. Candidates are sorted by combined score, then distance from the current setting, then feature values. The reproduced rank-1 setting is an **observed training configuration selected by model estimates**, not an experimentally validated optimum or manufacturing recommendation. The CSV was downloaded to the user's Downloads folder, outside the project package.

## Historical held-out ML evaluation

The values below are read from the saved `data/model_results/model_comparison.csv`; they are historical results, not a new training run. Test results used 39 held-out observations; the corresponding process groups are disjoint from training groups.

| Target | Model | Test MAE (mm) | Test RMSE (mm) | Test R² |
|---|---|---:|---:|---:|
| Height | Linear Regression | 0.714815 | 0.971765 | 0.031004 |
| Height | Random Forest (deployed) | 0.618525 | 0.834779 | 0.284940 |
| Height | Gradient Boosting | 0.652918 | 0.895276 | 0.177542 |
| Height | MLP | 0.721761 | 0.907827 | 0.154322 |
| Width | Linear Regression | 0.812562 | 0.961706 | 0.004693 |
| Width | Random Forest (deployed) | 0.515383 | 0.687034 | 0.492042 |
| Width | Gradient Boosting | 0.537521 | 0.704441 | 0.465975 |
| Width | MLP | 0.884354 | 1.145961 | −0.413228 |

These are limited historical hold-out estimates on the prepared dataset. They are not external validation, prediction confidence intervals, or evidence of physical measurement accuracy.

## Physical experimental validation

**Not performed.** Geometry targets remain provisional, and the models have not been externally or physically validated. Model predictions are estimates, not physical measurements. Target deviation is not predictive error or measurement noise. Exploratory rankings are research-only and are not verified manufacturing settings.

## Release blockers and recommended actions

1. Replace or remove `enableCORS = false` and verify the deployed configuration behind the intended hosting/proxy setup.
2. Keep private datasets out of public distribution. The submission README documents that the original workbook and row-level processed data are intentionally omitted; provide authorized data only in a private reproduction environment. Do not use ANSYS peak temperature as interpass temperature.
3. Change the missing candidate-data message to avoid exposing local absolute paths. Exploratory search must remain unavailable until authorized candidate data is supplied.
4. Reject non-finite process inputs and geometry targets in the validation layer, with focused tests for NaN and infinities.
5. Before publishing, establish repository ignore/staging controls and inspect the exact files to be uploaded. This workspace has no Git metadata or root `.gitignore`, and a public push cannot be assessed from the current state.

The Streamlit app was left running on port 8503 after verification.
