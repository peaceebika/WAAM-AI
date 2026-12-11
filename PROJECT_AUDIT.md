# WAAM-AI Project 6 - Initial Workspace Audit

## Scope and evidence

This audit inspected the three files in the requested folders:

- `01_Experimental_Data/01_Experimental_Data.xlsx`
- `02_Ansys_Data/02_Ansys_Data.xlsx`
- `03_Project_Proposal/03_Project_Proposal.pdf`

The original source files were not modified. No measurements were added or invented, and no model was trained.

## Project proposal

The proposal defines the intended application as a regression-based geometry prediction and process-tuning tool.

### Stated inputs

- Voltage
- Wire Feed Speed (WFS)
- Travel Speed
- CTWD
- Interpass Temperature

### Stated outputs

- Bead Height
- Bead Width
- Geometry Quality/status

The proposed decision-support layer compares predictions to desired targets and recommends process adjustments. The proposal example reports height and width in mm. It proposes Linear Regression, Random Forest, Gradient Boosting, and MLP, with RMSE, MAE, and R2 as model metrics.

The proposal proposes a Python/Streamlit implementation using Scikit-Learn and neural-network libraries.

## Experimental workbook inventory

The workbook has five worksheets:

| Worksheet | Workbook dimensions | Nonblank experiment IDs | Unique IDs | Repeated IDs |
|---|---:|---:|---:|---:|
| `L1` | 1016 x 77 | 1014 | 1014 | 0 |
| `L2` | 203 x 79 | 200 | 199 | 1 |
| `STUDY-1` | 22 x 77 | 20 | 20 | 0 |
| `STUDY-2` | 1016 x 77 | 1014 | 1014 | 0 |
| `STUDY-3` | 1016 x 77 | 1014 | 1014 | 0 |

The three worksheets `L1`, `STUDY-2`, and `STUDY-3` are byte-for-byte identical in all 77 inspected data columns and row values (using the worksheet data and headers). They should not be counted as three independent experimental datasets.

### Available experimental variables

Rows 1-2 of the experimental sheets show the following process and profile structure:

- `EXPERIMENTS` / `LAYERS`: experiment or layer identifier
- `Voltage`
- `Wire Feed Speed(WFS)`
- `Travel Speed (mm/min)`
- `CTWD (Working Distance)`
- `TinT` or `Interpass Temp`

The geometry sections contain profile measurements rather than a clearly defined, unambiguous single bead-height and bead-width column:

- Height profile columns `PH`, `P1`, `P2`, `P3`, `P4`, `P5`, `PL`
- Width profile columns at each profile position, including `W0` through `W4`
- Additional workbook labels include `AvW`, `VarW`, `AvH`, and `VarH`

No unit is printed on every geometry header. The proposal's example and design context indicate mm, but the workbook itself does not provide a complete or consistent geometry-units legend. This should be confirmed with the data owner rather than assumed.

### Experimental measurement counts

For `L1`:

- 1014 unique experiment IDs
- 1014 rows with Voltage, WFS, Travel Speed, and CTWD
- 1010 rows with numeric values in the seven height-profile columns `PH` through `PL`
- Only 110 rows with populated width-profile values
- Only 107 rows with populated values in some lower/summary region
- 3 populated interpass-temperature cells: 0, 200, and 300
- 1011 missing interpass-temperature values

For `L2`:

- 200 experiment rows, of which 199 unique IDs
- 20 process rows; 180 rows do not contain process values because of the worksheet layout
- 21 populated height-profile rows
- 21 populated width-profile rows
- 5 populated interpass-temperature cells: 0 twice, 100, 200, and 300
- 195 missing interpass-temperature values

For `STUDY-1`:

- 20 experiment rows
- 18 rows have Voltage, WFS, Travel Speed, and CTWD
- 18 height-profile rows
- 18 width-profile rows
- 2 populated interpass-temperature cells: 0 and 350
- 18 missing interpass-temperature values

`STUDY-2` and `STUDY-3` are identical copies of `L1`, including the same missing-data pattern.

### Bead-height and bead-width targets

The workbook does **not** contain an explicit, consistently populated two-column target table named `Bead Height` and `Bead Width`.

- Height is represented by profile values `PH/P1/P2/P3/P4/P5/PL`.
- Width is represented by profile grids at the same profile positions.
- Some `AvW`, `VarW`, `AvH`, and `VarH` labels exist, but the corresponding source columns are not consistently populated in the workbook.
- The proposal states that bead height and width are the model outputs, but it does not define whether width or height should be a profile mean, maximum, or a specified cross-section value.

For implementation planning, one possible target definition is to derive a scalar height and width for each experiment from valid profile rows. However, this requires an explicit, domain-reviewed averaging rule. It must be clearly marked as a derived field and must not be presented as a raw measurement. No such derivation was performed in this audit.

## Missing values and repeats

### Experimental missing values

The interpass column is effectively not available for supervised modeling:

- `L1`: 3 populated, 1011 missing
- `L2`: 5 populated, 195 missing
- `STUDY-1`: 2 populated, 18 missing
- `STUDY-2` / `STUDY-3`: copies of `L1`, so do not add independent observations

Values of `0` occur in the interpass column. In the absence of an accompanying metadata/units definition, `0` should not be interpreted as a real 0-degree-Celsius process setting or automatically treated as missing. It requires domain confirmation.

The experimental geometry layout is sparse:

- `L1`/`STUDY-2`/`STUDY-3` have 1010 populated height-profile rows but only 110 rows with populated width profiles.
- `L2` has 21 height and width rows for only 20 process rows.
- `STUDY-1` has 18 usable height/width profile rows and 20 experiment IDs.
- Several planned summary/profile columns are blank in data-only values.

### Repeated experiments and configurations

`L1` has 1014 process records and 432 unique process configurations without interpass temperature, so 582 rows repeat an existing voltage/WFS/travel/CTWD combination.

The same 1014-row, 432-configuration pattern is repeated in the `STUDY-2` and `STUDY-3` copies.

`STUDY-1` has 20 records and 9 unique full process/interpass configurations.

`L2` has 200 rows with 7 unique process configurations in the same layout, including many rows that are blank outside the experiment-ID column.

There are no exact duplicate experiment IDs in `L1`, `STUDY-1`, `STUDY-2`, or `STUDY-3`. `L2` has one duplicated ID. These patterns indicate repeated process combinations, but not automatically repeated measurements; they cannot be used as replicate evidence until the repeated/associated profile rows are reconciled by the data owner.

## ANSYS workbook inventory

`02_Ansys_Data.xlsx` contains one worksheet, `Final_Reconciled_Dataset`, with 12,000 data rows and 14 columns.

The ANSYS columns are:

| Column | Unit / meaning shown by source |
|---|---|
| `Run` | Run number |
| `Voltage (V)` | V |
| `WFS` | Unit not stated in the worksheet |
| `Travel Speed (mm/min)` | mm/min |
| `CTWD (mm)` | mm |
| `Current (A)` | A |
| `Arc Power (W)` | W |
| `Peak Temp (�C)` | Header encoding is garbled; intended unit appears to be degrees C |
| `Max Cooling Rate (deg/s)` | deg/s |
| `Thermal Gradient (degC/mm)` | degC/mm |
| `Heat Accumulation (C.nodes)` | Unit/field label as stored |
| `HeatedZoneDepth (mm)` | mm |
| `HAZ Max Width (mm)` | mm |
| `HAZ Max Length (mm)` | mm |

### ANSYS quality

- 12,000 unique Run values, from 1 through 12,000
- No missing values in any column
- No exact duplicate rows
- No exact duplicate full input rows
- 11 voltage levels, 19 WFS levels, 11 travel-speed levels, and 23 CTWD values
- 284 current levels and 2,174 arc-power levels
- 11,984 unique combinations of Voltage/WFS/Travel Speed/CTWD
- Peak temperatures range from approximately 685.857 to 1448.422 in the stored data

The ANSYS workbook contains simulation outputs and heat-field metrics, but it contains no bead-height or bead-width measurements.

## Interpass-temperature assessment

Valid interpass-temperature measurements could not be established from the available files.

- The experimental `TinT` / `Interpass Temp` field exists, but nearly all cells are blank. There are isolated values of 0, 100, 200, 300, and 350, with no complete units legend or measurement methodology.
- The ANSYS workbook has no interpass-temperature column.
- The ANSYS `Peak Temp (�C)` column is a simulation peak temperature, not an interpass-temperature measurement.

Therefore, ANSYS peak temperature must not be used as a substitute for the experimental interpass temperature. Interpass temperature should remain excluded from model training until valid, measured, explicitly labeled values are available.

## Data-quality concerns

1. The same experimental workbook content appears in `L1`, `STUDY-2`, and `STUDY-3`; treating all three as independent would triple-count the same observations.
2. Interpass temperature is more than 99% missing in the main `L1`/`STUDY-2`/`STUDY-3` block and is missing for most `L2` and `STUDY-1` rows.
3. The meaning of interpass `0` values is not documented.
4. The bead-height and bead-width outputs are not stored as a complete, explicit scalar pair.
5. Width data is sparse and uses a dense profile layout rather than a clear average/maximum field.
6. Height, width, and process-unit definitions are inconsistent or incomplete across worksheet headers.
7. One `4,49` string appears in a profile field, while nearby values are numeric; it requires locale/type reconciliation.
8. `L2` contains many blank/layout rows and a duplicated experiment ID.
9. Repeated process combinations exist, but the workbook does not prove independent replicates or provide replicate/noise metadata.
10. The experimental workbook has no documented measurement uncertainty, sampling method, layer number, build location, repeat index, or train/test provenance.
11. The ANSYS data has no experimental bead-geometry targets and should not be joined by assumption to experimental rows.
12. The ANSYS peak-temperature header has a replacement-character encoding issue in the rendered column name. The original Excel value may need a source-file encoding/name correction.

## Recommended model inputs and outputs

### Recommended confirmed inputs

For an initial experimental model, use only variables with sufficient source coverage and explicit units:

- Voltage
- Wire Feed Speed
- Travel Speed
- CTWD

### Input on hold

- Interpass Temperature: do not use until measured values, units, and missing-value meaning are verified.

### Outputs

The model should ultimately predict:

- Bead Height
- Bead Width

Before implementation, define each output as a scalar derived from the raw profile or establish an existing scalar source. A proposed derivation for review is:

- Mean of valid height-profile positions `PH/P1/P2/P3/P4/P5/PL`
- Mean of valid width-profile positions across the defined cross-sections

This is only a proposed reconciliation rule, not an executed transformation or source claim. Document the rule, units, excluded points, and missing-value handling before modeling.

## Proposed software architecture

1. **Ingestion layer**
   - Read-only Excel loaders
   - Sheet-specific parsing
   - Input schema validation
   - Explicit removal of duplicate workbook copies

2. **Data reconciliation layer**
   - Reconcile experiment IDs
   - Reconcile profile-to-scalar height/width definitions
   - Normalize numeric strings and units
   - Preserve original raw values and provenance

3. **Feature layer**
   - Voltage
   - WFS
   - Travel Speed
   - CTWD

4. **Model layer**
   - Multi-output supervised regression
   - Candidate baseline: linear regression
   - Candidate ensembles: Random Forest and Gradient Boosting
   - Optional MLP only after the dataset size and target reconciliation are adequate
   - Group-aware train/validation splitting by experiment or process family

5. **Evaluation layer**
   - RMSE, MAE, and R2 for height and width separately
   - Residual diagnostics
   - Leakage checks
   - Replicate/group-aware cross-validation

6. **Decision-support layer**
   - Desired-height and desired-width comparison
   - Acceptable tolerance configuration
   - Parameter search constrained to observed ranges
   - Recommendation text and simple plots

7. **Streamlit application**
   - Process-input form
   - Predicted height/width
   - Target comparison
   - Geometry status
   - Process recommendations
   - Data-source and model-limitations disclosure

## Next implementation steps

1. Obtain or create a data dictionary defining units and the meanings of all profile fields and summary fields.
2. Confirm whether the isolated interpass-temperature values are real measurements and whether `0` means missing or a valid setting.
3. Confirm the bead-height and bead-width target definition, including which profile location/aggregation is used.
4. Remove `STUDY-2` and `STUDY-3` from the experimental dataset because they duplicate `L1`.
5. Reconcile and label the 1010-row height profile and 110-row width profile in `L1`, and reconcile `L2`/`STUDY-1` separately.
6. Add a corrected copy of the ANSYS Peak Temp header and any missing units metadata if ANSYS is later used.
7. Do not join ANSYS simulations to experiment rows solely by Run number or process parameters without a documented matching rule.
8. Create a cleaned analytical dataset as a new derived file or in-memory structure; do not alter the original files.
9. Establish experiment-level grouping and split strategy before model training.
10. Start with a small baseline model only after target reconciliation and interpass exclusion are complete.
