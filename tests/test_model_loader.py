from waam_ai.model_loader import load_model


def test_missing_model_is_explicitly_disabled(tmp_path):
    result = load_model(tmp_path / "missing.joblib")
    assert result.model is None
    assert "not found" in result.status
