from api_abuse_forensics import AbuseDetector, ModelTrainer
from web_dashboard.backend.app.services.simulator_service import SCENARIOS, scenario_event


def _train_detector(path, tmp_path):
    trainer = ModelTrainer(model_dir=tmp_path / "models", report_dir=tmp_path / "reports", models_to_train=("xgboost",))
    trainer.train_multiclass(path)
    return AbuseDetector(tmp_path / "models" / "multiclass_classifier.pkl")


def test_single_event_prediction_and_evidence(balanced_dataset_path, tmp_path):
    detector = _train_detector(balanced_dataset_path, tmp_path)
    result = detector.analyze_event(
        {
            "timestamp": "2026-04-30T10:00:00Z",
            "source_ip": "198.51.100.20",
            "user_agent": "Mozilla/5.0",
            "http_method": "GET",
            "endpoint_template": "/api/admin/users",
            "status_code": 403,
            "jwt_claims": {"sub": "user_001", "role": "customer", "jti": "token-123"},
            "expected_role": "admin",
        }
    )
    assert result.is_abuse
    assert result.label in {"bfla", "privilege_escalation_attempt", "abnormal"}
    assert any("admin" in item.lower() for item in result.evidence)


def test_dataframe_prediction(balanced_dataset_path, tmp_path, dataset_df):
    detector = _train_detector(balanced_dataset_path, tmp_path)
    analyzed = detector.analyze_dataframe(dataset_df.head(10))
    assert len(analyzed) == 10
    assert {"is_abuse", "label", "risk_score", "evidence"}.issubset(analyzed.columns)


def test_dashboard_simulation_scenarios_detect_expected_labels(balanced_dataset_path, tmp_path):
    detector = _train_detector(balanced_dataset_path, tmp_path)
    for scenario in SCENARIOS:
        result = detector.analyze_event(scenario_event(scenario))
        assert result.label == scenario
        assert result.is_abuse is (scenario != "normal")
        assert result.evidence
