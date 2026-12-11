# WAAM-AI Exploratory Process Tuning Report

## Status and scope

The application now has a functional, explicitly research-only process-search module. It uses the saved experimental Random Forest pair to rank possible process settings for educational exploration. It does not train models, alter source workbooks, apply settings to equipment, enable production recommendations, or claim manufacturing safety or validation.

The module is available only when both experimental models load with their expected provisional metadata and feature order. It requires the user to acknowledge the research-only warning before running a search. The existing production-recommendation control remains disabled.

## Candidate data and search method

- Source: `data/processed/combined_height_width.csv`.
- Candidate pool: rows labeled `train` in the existing leakage-resistant Stage 3B partition; held-out rows are excluded.
- The training partition has 88 observations representing 26 unique process configurations. Repeated observations of the same configuration are counted for provenance but collapsed to one candidate setting.
- Each candidate is an exact observed configuration in the training partition. The search does not independently combine feature levels, interpolate, sample continuous settings, or use validation/test process configurations.
- Candidate feature order is checked against model metadata and is exactly `Voltage`, `Wire Feed Speed`, `Travel Speed (mm/min)`, `CTWD (mm)`.
- Optional maximum absolute changes are applied relative to the user-entered current setting. A search with no candidates under the selected constraints reports an error instead of relaxing the constraints.
- The separately displayed current setting is predicted for comparison, but is not treated as an observed candidate. It may be outside the experimental support domain.

The current setting's support indicator is based on normalized Euclidean distance to the nearest unique training configuration. Feature distances are scaled by each feature's range in the training candidate pool. An unobserved current setting is labeled near-supported only when its nearest-neighbor distance is no greater than the 95th percentile of leave-one-out nearest-neighbor distances among training configurations; otherwise it is labeled poorly supported. This descriptive threshold is not a validity guarantee. Search candidates are exact training configurations and are labeled as such.

## Scoring and tolerance assessment

For each candidate, both saved models predict bead height and bead width using the validated four-feature order. The result includes the two predictions, signed deviations (`prediction - requested target`), normalized absolute deviations, a weighted combined score, tolerance assessments, support status, distance from the current setting, and ranking rationale.

For a target with a positive user tolerance, its absolute deviation is divided by that tolerance. If the tolerance is zero, the corresponding held-out Random Forest RMSE is used as a finite score scale; if that RMSE is also zero, a small positive numerical floor is used. User weights must be non-negative and cannot both be zero. A tolerance is met when absolute deviation is within the requested tolerance, with a `1e-12 mm` numerical allowance for floating-point comparison. Zero tolerances are accepted by the search logic, although the current Streamlit numeric inputs use a positive minimum.

The score is only a way to rank model outputs against requested targets. It is not a physical objective, process-safety measure, or probability of tolerance compliance. Candidate estimates are not actual measurements.

## Model performance shown in the application

The interface reads the saved held-out Random Forest metrics from `data/model_results/model_comparison.csv`:

| Provisional target | Held-out MAE | Held-out RMSE | Test observations |
|---|---:|---:|---:|
| Bead height | 0.618525 mm | 0.834779 mm | 39 |
| Bead width | 0.515383 mm | 0.687033 mm | 39 |

These are retrospective errors on the Stage 3B held-out partition. The training script also used held-out RMSE to choose the Random Forest artifacts, so these comparison scores are not an untouched post-selection estimate. They are not confidence intervals and do not guarantee error bounds for a proposed candidate. The dataset has provisional geometry labels, a small held-out sample, and no external validation. See `MODEL_EVALUATION_REPORT.md` for the process-group split details and broader model comparison.

## User workflow

1. Enter current process parameters and requested height/width targets and tolerances in the main form.
2. Expand **Search constraints and objective weights**. Optionally constrain each parameter's maximum absolute change from the current setting and set the relative height/width weights.
3. Acknowledge the research-only warning and run **Run exploratory search**.
4. Review the current-setting baseline and ranked, observed training configurations. The table shows predicted geometry separately from signed target deviations and tolerance status.
5. Review the side-by-side height and width deviation plots. Dashed lines indicate the requested tolerance.
6. Export every ranked candidate to CSV if desired.

## Verification

Automated coverage in `tests/test_tuning.py` checks model feature order against direct `predict()` calls, candidate-domain restrictions, adjustment limits, finite zero-tolerance scoring, tolerance decisions, support flags, model/schema errors, ranking, CSV output, invalid values, and saved held-out metric loading.

## Limitations and remaining validation

- The target definitions remain provisional; the reported labels are not confirmed physical definitions of average bead height or width.
- Model performance is modest and based on only 39 held-out observations per target. The test metrics must not be interpreted as candidate-level guarantees.
- Only process configurations present in the training partition can be recommended as search candidates, but being previously observed does not mean a setting is safe, optimal, or repeatable.
- The near-support classification of the current setting is a heuristic proximity description, not a multivariate applicability-domain certification.
- Source workbook ambiguities, including the physical interpretation of PH, PL, and the W0-W4 width profiles, remain unresolved as documented in `DATA_PREPARATION_REPORT.md`.
- Experimental validation, confirmed geometry definitions, broader independently collected data, and qualified manufacturing review remain necessary before any production optimization or recommendations can be considered.
- No setting is sent to welding equipment, machine controllers, or other external systems. Automatic production recommendations remain disabled.
