import json
from pathlib import Path

import joblib
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "data" / "model_results"


def test_model_comparison_contains_four_models_for_both_targets():
    comparison = pd.read_csv(RESULTS_DIR / "model_comparison.csv")
    assert set(comparison["target"]) == {"height", "width"}
    assert set(comparison["model"]) == {
        "Linear Regression",
        "Random Forest",
        "Gradient Boosting",
        "MLP",
    }


def test_provisional_models_load_and_predict():
    for target in ("height", "width"):
        model_path = MODELS_DIR / f"provisional_{target}_random_forest.joblib"
        model = joblib.load(model_path)
        prediction = model.predict(pd.DataFrame([{
            "Voltage": 18.0,
            "Wire Feed Speed": 200.0,
            "Travel Speed (mm/min)": 300.0,
            "CTWD (mm)": 12.0,
        }]))
        assert len(prediction) == 1


def test_metadata_marks_models_as_not_production_validated():
    for target in ("height", "width"):
        metadata_path = MODELS_DIR / f"provisional_{target}_random_forest_metadata.json"
        with metadata_path.open("r", encoding="utf-8") as handle:
            metadata = json.load(handle)
        assert metadata["status"] == "PROVISIONAL_RESEARCH_TARGET_NOT_PHYSICALLY_VALIDATED"
        assert metadata["production_enabled"] is False
        assert metadata["automatic_recommendations_enabled"] is False
