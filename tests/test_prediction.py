import numpy as np

from waam_ai.prediction import predict_geometry


class TwoOutputModel:
    def predict(self, features):
        assert list(features.columns) == [
            "Voltage",
            "Wire Feed Speed",
            "Travel Speed (mm/min)",
            "CTWD (mm)",
        ]
        return np.array([[4.2, 5.3]])


def test_prediction_adapter_requires_two_outputs():
    result = predict_geometry(
        TwoOutputModel(),
        {
            "Voltage": 18.0,
            "Wire Feed Speed": 200.0,
            "Travel Speed (mm/min)": 300.0,
            "CTWD (mm)": 12.0,
        },
    )
    assert result.height_mm == 4.2
    assert result.width_mm == 5.3
