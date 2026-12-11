# WAAM-AI Project 6 — Final Submission Checklist

## Completed

- [x] Academic report prepared in Markdown and PDF with provisional target definitions and scientific limitations.
- [x] Model metrics transcribed and checked against `data/model_results/model_comparison.csv`.
- [x] Performance, held-out prediction, actual application-output, and workflow figures generated from project results or verified application behavior.
- [x] Concise presentation deck, demonstration script, and screen-recording checklist prepared.
- [x] `submission/` package organized with application source, configuration, CSS, dependencies, tests, aggregate metric results, model artifacts, report, figures, and demonstration materials.
- [x] Original experimental and ANSYS workbooks and row-level processed datasets excluded from the package because redistribution permission was not established.
- [x] Research model metadata retained; production recommendation and equipment-control status remain disabled.
- [x] Final complete project test suite run; results recorded in the report and package README.
- [x] Packaged Streamlit startup and browser smoke check completed; see below.

## Manual action required

- [ ] Confirm academic submission rules, citation style, author details, and any institution-specific cover page requirements.
- [ ] Obtain data-owner permission before privately supplying source or derived datasets to any recipient.
- [ ] Privately provide `data/processed/combined_height_width.csv` to enable the packaged exploratory candidate search.
- [ ] Confirm PH/PL, lower-plus-upper height aggregation, W0–W4 interpretation, geometry units, and the intended AvH/AvW definitions with a WAAM/metrology domain owner.
- [ ] Obtain independently collected external experiments and conduct a pre-specified validation before making scientific or manufacturing performance claims.
- [ ] Record the live application demonstration using the checklist in `submission/presentation/SCREEN_RECORDING_CHECKLIST.md`. **No video has been recorded or included.**

## Verification notes

- Metrics source: `data/model_results/model_comparison.csv`.
- Model metadata: `models/provisional_*_random_forest_metadata.json`.
- Complete test suite: `python -m pytest -q` — **32 passed**.
- Browser verification: packaged app startup tested using the documented Streamlit command; experimental model and default predictions displayed. Desktop and narrow-window layout checked; no horizontal overflow observed.
- Exploratory tuning in the package requires the privately supplied prepared candidate file. Source-workspace tests ran with that file available; the package does not redistribute it.

## Not claimed

- No model is physically or externally validated.
- No target definition is confirmed as a manufacturing standard.
- No process setting is safe, optimal, or guaranteed to meet a tolerance based on this software.
- No demonstration video exists.
