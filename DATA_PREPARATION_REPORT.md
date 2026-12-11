# WAAM Experimental Dataset Preparation Report

## 1. Source and scope

This Stage 2 preparation used only:

- `01_Experimental_Data/01_Experimental_Data.xlsx`
- `PROJECT_AUDIT.md` findings

The ANSYS workbook was not used. The proposal PDF was not used as a measurement source.

The original workbook was opened read-only and was not changed.

## 2. Workbook reconciliation

### Worksheet handling

| Worksheet | Handling |
|---|---|
| `L1` | Primary broad experimental source |
| `L2` | Used as an additional source |
| `STUDY-1` | Used, but exact duplicate measurements are removed |
| `STUDY-2` | Excluded because it is an exact copy of `L1` |
| `STUDY-3` | Excluded because it is an exact copy of `L1` |

The audit verified that `STUDY-2` and `STUDY-3` contain the same worksheet data and values as `L1`. Including them would multiply-count observations.

### L1, L2, and STUDY-1 relationship

The three source sheets have different layouts and row semantics:

- `L1` contains 1014 process rows and 1010 rows with reconciled height-profile values.
- `STUDY-1` contains 20 experiment rows and is a smaller study sheet. It overlaps some process/profile measurements with `L1`, but its experiment identifiers are integer layer numbers rather than `L1` decimal IDs.
- `L2` contains 200 rows, but most rows are layout or experiment-number rows without process parameters. The usable process and geometry rows occur later in the sheet.

Cross-sheet duplicates were removed only when the process parameters, complete height profile, and complete width profile (when present) were identical. Measurements with the same process parameters but different geometry remain separate observations.

## 3. Measurement structure

### Height

The workbook defines seven height-profile locations:

- `PH`
- `P1`
- `P2`
- `P3`
- `P4`
- `P5`
- `PL`

In `L1` and `STUDY-1`, columns `G:M` contain workbook formulas:

```text
G:M = IF(COUNTA(lower_profile_cell, upper_profile_cell) = 0, "", lower_profile_cell + upper_profile_cell)
```

Thus, each `G:M` value is the workbook's reconciled height-profile value. The formula explicitly combines corresponding lower (`BK:BQ`) and upper (`BS:BY`) height-profile fields; it does not average the two. When the lower field is blank, the formula returns the upper value.

The prepared `AvH_mm` is the arithmetic mean of all seven valid reconciled height-profile values:

```text
AvH_mm = mean(PH, P1, P2, P3, P4, P5, PL)
```

`VarH_mm2` is the population variance of those seven values:

```text
VarH_mm2 = population_variance(PH, P1, P2, P3, P4, P5, PL)
```

This derivation was chosen because the existing workbook does not contain a populated or explicitly defined scalar `AvH`/`VarH` formula for the reconciled data. It is a proposed descriptive aggregate, not an asserted raw measurement definition.

Incomplete height profiles were excluded from the height target. Missing profile positions were not imputed.

### Width

The worksheet stores width as a grid of seven longitudinal profile positions and five lateral positions:

```text
PH, P1, P2, P3, P4, P5, PL
W0, W1, W2, W3, W4
```

The workbook has no complete, general formula or explicitly populated scalar width summary for these grids.

The prepared `AvW_mm` is the arithmetic mean of all 35 values in a complete width grid:

```text
AvW_mm = mean(all W0-W4 values at PH/P1/P2/P3/P4/P5/PL)
```

`VarW_mm2` is the population variance of those 35 values.

Incomplete width grids were excluded. Missing width values were not imputed.

The mean of all 35 grid values is a defensible proposed summary, but it weights different lateral positions and longitudinal positions equally. The workbook does not establish that this is the intended bead-width definition. The individual 35 grid values are retained in the output files for traceability.

### Variance convention

All variance targets use population variance, not sample variance. This is appropriate for a complete set of recorded profile points, but it should be confirmed before use as a physical process-variability metric.

## 4. Numeric normalization

The four primary inputs are numeric and were checked for valid numeric values.

Comma-decimal values were normalized only when the text matched an unambiguous decimal pattern such as `4,49`, converted to `4.49`. The value is retained with its provenance. No thousands-separator or other locale ambiguity was inferred.

Interpass temperature was excluded.

## 5. Prepared datasets

The derived files are in `data/processed/`:

| File | Rows | Target(s) |
|---|---:|---|
| `height_prediction.csv` | 1007 | `AvH_mm`, `VarH_mm2` |
| `width_prediction.csv` | 127 | `AvW_mm`, `VarW_mm2` |
| `combined_height_width.csv` | 127 | Both height and width targets |

The files contain no imputed missing geometry labels.

### Height dataset sources

After duplicate-workbook and cross-source reconciliation:

- `L1`: 986 records
- `L2`: 20 records
- `STUDY-1`: 1 record

431 unique four-input process configurations are present in the height dataset.

### Width and combined dataset sources

- `L1`: 106 records
- `L2`: 20 records
- `STUDY-1`: 1 record

35 unique four-input process configurations are present.

The combined file is a strict inner pairing: a row appears only if both the seven-point height profile and 35-point width grid are complete and refer to the same source experiment.

## 6. ML inputs

Every prepared dataset uses only:

- `Voltage`
- `Wire Feed Speed`
- `Travel Speed (mm/min)`
- `CTWD (mm)`

The following were excluded:

- Interpass temperature
- ANSYS peak temperature
- Current
- Arc power
- Thermal gradient
- Cooling rate
- All other ANSYS fields

The source workbook does not explicitly state the `Wire Feed Speed` unit. For application display, `in/min` is adopted as a provisional inference, not a source-confirmed fact. The recorded numeric values are unchanged and have not been converted; confirm the inferred unit with the source owner.

## 7. Target ranges

Programmatic checks found:

| Dataset | Target | Minimum | Maximum |
|---|---|---:|---:|
| Height | `AvH_mm` | 0.9814 | 8.8986 |
| Height | `VarH_mm2` | 0.0071 | 1.3519 |
| Width | `AvW_mm` | 3.3026 | 8.3714 |
| Width | `VarW_mm2` | 0.3759 | 5.1706 |
| Combined | `AvH_mm` | 1.8814 | 7.3986 |
| Combined | `AvW_mm` | 3.3026 | 8.3714 |

The unit names `mm` and `mm2` are used provisionally for geometric mean and variance. Final units require source-owner confirmation.

## 8. Missing values

The derived files contain no missing model inputs or target values.

Missing geometry profiles were removed. They were not filled or estimated.

Interpass temperature was not carried into the derived files.

## 9. Duplicate handling

Exact duplicate worksheets `STUDY-2` and `STUDY-3` were excluded.

Within and across `L1`, `L2`, and `STUDY-1`, records were deduplicated only by the combination of:

- Four process parameters
- Complete reconciled height profile
- Complete width profile, if present

Repeated process configurations with different geometry remain in the datasets. The programmatic checks found no exact duplicate full rows in the output files.

No duplicate width or height record is used in both model data and held-out data within the same process group.

## 10. Data leakage protection

The process configuration is the group key:

```text
(Voltage, Wire Feed Speed, Travel Speed, CTWD)
```

A deterministic SHA-256 process-key hash assigns each complete process group to either `train` or `held_out`. It establishes the following partitions before model fitting:

| Dataset | Train | Held out |
|---|---:|---:|
| Height | 771 | 236 |
| Width | 127 | 39 |
| Combined | 127 | 39 |

The programmatic validation verifies that no process group appears in both partitions.

This is a first defensible process-group split. It does not replace a future experiment-family or build-ID split. Because source experiment IDs are incomplete and not standardized across sheets, the process key is the strongest currently verified grouping rule.

For later training, use only the `train` rows during model selection and fit only after feature preprocessing choices are established. Evaluate once on `held_out` without tuning against it.

## 11. Programmatic checks

The script `prepare_waam_data.py` performs these checks:

- Required model inputs contain no missing values
- Targets contain no missing values
- Targets are numeric and positive
- No exact duplicate output rows
- No process group appears in both train and held-out partitions
- Complete width grids contain 35 values
- Complete height profiles contain seven values

The script can be rerun to regenerate all three CSV files. It does not alter the source workbook.

## 12. Data limitations and unresolved assumptions

1. The workbook's scalar `AvH` and `AvW` fields are not populated or explicitly formula-defined in a way that establishes their final physical definitions.
2. The `G:M` height formula combines lower and upper height profiles rather than averaging them. The meaning of this sum as physical bead height requires domain confirmation.
3. The proposed `AvW` is an arithmetic mean across 35 grid readings; another physical width definition, such as a maximum or central cross-section width, may be more appropriate.
4. The variance targets are descriptive profile variance, not necessarily repeatability or measurement uncertainty.
5. The source does not provide explicit measurement uncertainty, layer/pass role, repeat index, or consistent experiment family IDs.
6. Repeated process configurations are present, but repeated measurements may not be true biological or manufacturing replicates.
7. The wire-feed-speed unit is not stated in the source headers.
8. The geometry units are consistent only provisionally with mm from the project proposal and source values.
9. `L2` has sparse process/layout rows and one duplicate experiment ID in the audit.
10. `STUDY-1` has 18 valid measurement rows in the source but contributes little independent data after cross-sheet reconciliation.

## 13. Paired-observation verification

The paired file was verified again against the original worksheet rows and formula cells. The source breakdown is:

| Source worksheet | Valid paired observations in final file |
|---|---:|
| `L1` | 106 |
| `L2` | 20 |
| `STUDY-1` | 1 |
| **Total** | **127** |

The `STUDY-1` count is small because its remaining complete pairs duplicate `L1` process and geometry data and are removed by the cross-sheet reconciliation. The three full-copy worksheets `L1`, `STUDY-2`, and `STUDY-3` are not counted independently. The paired file contains no `STUDY-2` or `STUDY-3` provenance.

Before cross-sheet deduplication, the independent source recount found 106 complete pairs in `L1`, 20 in `L2`, and 17 in `STUDY-1`. The L2 and L1 counts include paired rows containing comma-decimal text that was normalized only where the text clearly represented a decimal, such as `4,49` to `4.49`. The remaining 16 `STUDY-1` pairs were exact duplicates of the same process and complete geometry already represented by `L1` or `L2` and were excluded.

### Exact height formula

For each source row, the workbook `G:M` cells are the reconciled height-profile values. Their formulas pair a lower and upper profile at the same longitudinal position:

```text
PH = lower_height(PH) + upper_height(PH)
P1 = lower_height(P1) + upper_height(P1)
P2 = lower_height(P2) + upper_height(P2)
P3 = lower_height(P3) + upper_height(P3)
P4 = lower_height(P4) + upper_height(P4)
P5 = lower_height(P5) + upper_height(P5)
PL = lower_height(PL) + upper_height(PL)
```

If only one member of the lower/upper pair exists, the workbook formula keeps that numeric member rather than averaging or imputing another member. All paired records require all seven reconciled `G:M` values to be numeric:

```text
AvH = (PH + P1 + P2 + P3 + P4 + P5 + PL) / 7
```

The corresponding workbook formula/reference values were checked against cached values for `L1`, `L2`, and `STUDY-1`; no formula/cached mismatch was found.

PH and PL are included in the average because they are named in the workbook's seven-position profile and there is no workbook instruction excluding either endpoint. This remains a physical assumption: the workbook does not establish whether PH and PL represent entire beads, pass boundaries, lower/upper profile extrema, or less representative locations.

### Exact width formula

The width grid uses seven longitudinal positions:

```text
PH, P1, P2, P3, P4, P5, PL
```

At each position, the workbook stores five lateral readings:

```text
W0, W1, W2, W3, W4
```

The 35-point width mean used by the prepared data is:

```text
AvW = sum(W0 through W4 at PH, P1, P2, P3, P4, P5, PL) / 35
```

The exact five-column groups are:

- PH: `T:X`
- P1: `Z:AD`
- P2: `AF:AJ`
- P3: `AL:AP`
- P4: `AR:AV`
- P5: `AX:BB`
- PL: `BD:BH`

All 35 values must be numeric for a paired observation. No W0-W4 value is dropped and no lateral or longitudinal weighting is applied. The workbook does not define whether W0-W4 describe transverse cross-sections, offsets, or separate edge/center measurements. It also does not define whether `PH` and `PL` should carry the same weight as P1-P5.

The width variance in the prepared files is the population variance across the same 35 values:

```text
VarW = population_variance(all 35 PH/P1/P2/P3/P4/P5/PL W0-W4 values)
```

The height variance is separately the population variance across `PH, P1, P2, P3, P4, P5, PL`.

### Same-observation pairing

For every final row, `AvH` and `AvW` were calculated from `G:M` and `T:BH` (excluding position header labels) in the same source worksheet and source row. The CSV retains `source_sheet`, `source_row`, `experiment_id`, process parameters, and a process-key group. Programmatic verification found:

- no exact source-sheet/source-row duplicates
- no duplicate process/height/width combinations
- no process group shared between train and held-out partitions
- no ANSYS fields used

The exact duplicate worksheets `STUDY-2` and `STUDY-3` were excluded rather than deleted or rewritten.

## 14. ML readiness

### Height

The height dataset is ready for an initial baseline experiment only under the documented seven-point mean and population-variance definitions. It has 1007 complete observations, but these include repeated process configurations and should be split only by the process group.

### Width

The width dataset is substantially smaller, with 127 complete observations. It should be considered a pilot dataset rather than a mature experimental training set. The 35-point mean/variance target assumption should be confirmed before training.

### Combined

The combined dataset is valid only as a paired-observation dataset. It contains 127 rows and is suitable for a multi-output baseline only after target physical definitions are approved.

### Overall status

The datasets are structurally machine-learning-ready: process inputs align, targets are complete, units are labeled provisionally, duplicates are controlled, and partitions are established.

**Recommendation:** The 127-row paired dataset is **not scientifically ready for model training yet**. It has a complete input/target pair structure and process-group-held-out partition, but its width target is a 35-value mean with equal weighting, and the height target averages seven profile values derived from lower-plus-upper formula sums. Neither physical aggregation is confirmed by the workbook.

The recommended next step is domain confirmation of:

- whether PH and PL are valid representative height positions;
- whether the lower-plus-upper `G:M` values represent bead height;
- whether W0-W4 are lateral or transverse positions and whether their mean is the intended bead width;
- whether PH and PL should carry different or no weight in a scalar width;
- whether population variance is an appropriate target.

Only after those definitions are confirmed should these targets be used for model training. The height-only dataset may be usable for a preliminary technical baseline, but the current report does not recommend it for scientific inference until the aggregation assumptions are resolved.

## 15. Stage 3B provisional machine-learning results

### Method

The 127-row paired dataset was split before fitting using the existing process-group partition:

- training rows: 88
- held-out test rows: 39
- split key: `(Voltage, Wire Feed Speed, Travel Speed, CTWD)`
- no process group appears in both partitions

Only four inputs were used:

- `Voltage`
- `Wire Feed Speed`
- `Travel Speed (mm/min)`
- `CTWD (mm)`

Interpass temperature and every ANSYS field were excluded. Within training, five-fold `GroupKFold` cross-validation used process groups, with 26 unique process groups available for cross-validation.

The compared height target was the provisional `AvH_mm`. The compared width target was the provisional `AvW_mm`. The models did not train on the population variance targets.

The candidate models were:

- Linear Regression
- Random Forest
- Gradient Boosting
- MLP

Each model was trained separately for height and width. Random state 42 was used where supported.

### Held-out results

| Target | Model | Train rows | Test rows | Test MAE | Test RMSE | Test R2 |
|---|---|---:|---:|---:|---:|---:|
| Height | Linear Regression | 88 | 39 | 0.714815 | 0.971765 | 0.031004 |
| Height | Random Forest | 88 | 39 | 0.618525 | 0.834779 | 0.284940 |
| Height | Gradient Boosting | 88 | 39 | 0.652918 | 0.895276 | 0.177542 |
| Height | MLP | 88 | 39 | 0.721761 | 0.907826 | 0.154322 |
| Width | Linear Regression | 88 | 39 | 0.812562 | 0.961706 | 0.004693 |
| Width | Random Forest | 88 | 39 | 0.515383 | 0.687033 | 0.492042 |
| Width | Gradient Boosting | 88 | 39 | 0.537521 | 0.704441 | 0.465975 |
| Width | MLP | 88 | 39 | 0.884354 | 1.145961 | -0.413228 |

The lowest held-out RMSE for height was Random Forest: MAE 0.618525 mm, RMSE 0.834779 mm, R2 0.284940. The lowest held-out RMSE for width was also Random Forest: MAE 0.515383 mm, RMSE 0.687033 mm, R2 0.492042.

Group-aware cross-validation means are also retained in `data/model_results/model_comparison.csv`.

### Saved results

The reproducible training code is `train_models.py`. It creates:

- `data/model_results/model_comparison.csv`
- `data/model_results/best_models.csv`
- `data/model_results/height_test_predictions.csv`
- `data/model_results/width_test_predictions.csv`
- `data/model_results/height_actual_vs_predicted.png`
- `data/model_results/width_actual_vs_predicted.png`
- `data/model_results/height_residuals.png`
- `data/model_results/width_residuals.png`

The provisional lowest-RMSE artifacts are:

- `models/provisional_height_random_forest.joblib`
- `models/provisional_height_random_forest_metadata.json`
- `models/provisional_width_random_forest.joblib`
- `models/provisional_width_random_forest_metadata.json`

The JSON metadata records the model name, target definition, feature names, partition counts, and explicit research-only status.

### Limitations and blockers

- The target definitions remain provisional, and the workbook does not confirm the physical meaning of PH, PL, lower-plus-upper height sums, W0-W4, or equal-width weighting.
- The 127-row paired dataset is small and is not sufficient for confident generalization.
- Process-group splitting prevents exact process configurations from appearing across partitions, but it does not establish experiment-level independence.
- There was no external validation or confirmation of manufacturing performance.
- Five-fold group CV and 39-row held-out test sets can produce unstable estimates.
- No model is physically validated.
- No Streamlit prediction or process-recommendation control was enabled.
- Interpass temperature was not used because valid measurements are insufficient.
- ANSYS outputs were not used because no valid experimental association has been established.

### Physical-validation recommendation

Do not claim these results are deployment-ready or physically validated. No unsupported production predictions or automatic recommendations should be enabled until the bead-height and bead-width definitions are confirmed, a larger validated dataset is available, and external test data demonstrate acceptable performance.
