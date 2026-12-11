from waam_ai.config import load_config
from waam_ai.recommendation import recommend_parameters


class TwoOutputModel:
    def predict(self, features):
        # Return an output exactly matching the target for every tested setting.
        return [[4.0, 5.0] for _ in range(len(features))]


def test_recommendation_architecture_returns_parameters():
    recommendation = recommend_parameters(
        TwoOutputModel(),
        {
            "Voltage": 18.0,
            "Wire Feed Speed": 200.0,
            "Travel Speed (mm/min)": 300.0,
            "CTWD (mm)": 12.0,
        },
        target_height_mm=4.0,
        target_width_mm=5.0,
        height_tolerance_mm=0.25,
        width_tolerance_mm=0.25,
        config=load_config(),
        candidates_per_parameter=3,
    )
    assert recommendation.parameters is not None
    assert recommendation.parameters["Voltage"] >= 12.0
