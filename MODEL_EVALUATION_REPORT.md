# Stage 4: Model Evaluation Review

## Scope

This review evaluates only the 127-row paired experimental research dataset prepared in Stage 2 and trained in Stage 3B. It does not establish a physically validated bead-height or bead-width model.

The two target definitions remain provisional:

- Height: arithmetic mean of the seven reconciled `PH/P1/P2/P3/P4/P5/PL` values in workbook columns `G:M`, where the existing workbook formulas sum corresponding lower and upper profile values.
- Width: arithmetic mean of 35 complete `W0-W4` grid values across `PH/P1/P2/P3/P4/P5/PL`.

The targets and units require physical confirmation before scientific or manufacturing use.

## Validation strategy

### Held-out partition

The 127 observations were divided using the process configuration:

```text
(Voltage, Wire Feed Speed, Travel Speed, CTWD)
```

- Training: 88 observations
- Held-out test: 39 observations
- Unique process groups in training: 26
- Five-fold `GroupKFold` cross-validation was used within training
- No process group was shared between train and held-out partitions

This is stronger than a random row split because repeated process configurations are kept together, but it is not equivalent to an experiment-level or external validation split.

The training script ranks the candidate models by held-out test RMSE and uses the lowest-RMSE model for the saved artifacts. Thus, although held-out rows were not used to fit model parameters, this partition did inform model selection. The reported held-out scores are comparative results and may be optimistically biased after selection; they are not an untouched post-selection estimate. A new external dataset is required for final validation.

### Inputs

Only the following inputs were used:

- Voltage
- Wire Feed Speed
- Travel Speed
- CTWD

Interpass temperature and all ANSYS-derived fields were excluded.

## Comparison table

### Bead height

| Model | Train rows | Test rows | Test MAE (mm) | Test RMSE (mm) | Test R2 |
|---|---:|---:|---:|---:|---:|
| Linear Regression | 88 | 39 | 0.714815 | 0.971765 | 0.031004 |
| Random Forest | 88 | 39 | 0.618525 | 0.834779 | 0.284940 |
| Gradient Boosting | 88 | 39 | 0.652918 | 0.895276 | 0.177542 |
| MLP | 88 | 39 | 0.721761 | 0.907826 | 0.154322 |

### Bead width

| Model | Train rows | Test rows | Test MAE (mm) | Test RMSE (mm) | Test R2 |
|---|---:|---:|---:|---:|---:|
| Linear Regression | 88 | 39 | 0.812562 | 0.961706 | 0.004693 |
| Random Forest | 88 | 39 | 0.515383 | 0.687033 | 0.492042 |
| Gradient Boosting | 88 | 39 | 0.537521 | 0.704441 | 0.465975 |
| MLP | 88 | 39 | 0.884354 | 1.145961 | -0.413228 |

## Best-performing model

Random Forest has the lowest held-out test RMSE for both targets:

- Height: MAE 0.618525 mm, RMSE 0.834779 mm, R2 0.284940
- Width: MAE 0.515383 mm, RMSE 0.687033 mm, R2 0.492042

Gradient Boosting is the second-best held-out model for both targets. Linear Regression provides a weak baseline. MLP performs poorly on width and unstable across cross-validation.

## Cross-validation and overfitting review

The held-out test is too small and the target definitions are too provisional to make a confident overfitting claim.

| Target | Model | CV RMSE mean | Test RMSE | Comparison |
|---|---|---:|---:|---|
| Height | Random Forest | 0.884517 | 0.834779 | Test result is slightly better than CV |
| Width | Random Forest | 1.139990 | 0.687033 | Test result is better than CV |
| Height | MLP | 1.352879 | 0.907826 | Test improves substantially; CV is unstable |
| Width | MLP | 1.737393 | 1.145961 | Test improves substantially; CV is unstable |

For Random Forest, the comparable cross-validation and held-out RMSE values do not show a clear overfit from these metrics alone. The width result may reflect an easier held-out process distribution rather than stronger generalization.

For MLP, negative cross-validation R2 and much worse cross-validation RMSE indicate unstable generalization in the 88-row training set. MLP is not recommended as the first demonstration model.

Linear Regression's low R2 and Gradient Boosting's moderate result do not indicate clear separation in a dataset this small. No model can be declared free of overfitting without external validation.

## Demonstration justification

The results justify using the two Random Forest artifacts only for an educational, experimental demonstration:

- Random Forest is the strongest held-out performer by RMSE for each target.
- It has observable held-out performance rather than perfect training-only memorization.
- It uses only the four declared process inputs.

The results do not justify production use, safe process tuning, or a claim of scientific validity:

- only 39 test observations are available;
- the target definitions are not domain-confirmed;
- no external experiment was held out;
- R2 is modest for height and moderate for width;
- process-group splitting may not protect against experiment-family leakage;
- no measurement uncertainty or replicate metadata is available.

## 127-paired-observation limitations

- 106 paired observations came from `L1`, 20 from `L2`, and 1 from `STUDY-1`.
- `STUDY-2` and `STUDY-3` were excluded as exact copies of `L1`.
- Height and width profiles do not use a confirmed scalar bead-height or bead-width standard.
- PH and PL may not represent equivalent or representative measurement locations.
- Lower-plus-upper height-profile sums are workbook formulas, not necessarily a physical bead-height definition.
- W0-W4 are not physically defined by the workbook as lateral/edge/center measurements.
- Equal weighting of 35 width-grid values is a research assumption.
- Population variance is not a validated repeatability metric.
- The source header omits the Wire Feed Speed unit. The application labels the unchanged numeric values as `in/min` based on a provisional inference; the unit remains unconfirmed.
- No interpass-temperature measurements with sufficient coverage were available.
- No ANSYS association or external validation was established.

## Model artifact status

The Stage 3B artifacts are:

- `models/provisional_height_random_forest.joblib`
- `models/provisional_width_random_forest.joblib`

Both have JSON and joblib metadata that explicitly mark them as:

```text
PROVISIONAL_RESEARCH_TARGET_NOT_PHYSICALLY_VALIDATED
```

The Streamlit application must continue to label predictions as experimental. Production status and automatic recommendation status remain disabled.
