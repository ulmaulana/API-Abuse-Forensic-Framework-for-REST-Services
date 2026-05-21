from api_abuse_forensics.config import EXCLUDED_TRAINING_COLUMNS
from api_abuse_forensics.feature_builder import normalize_event
from api_abuse_forensics.preprocessing import build_preprocessor, prepare_model_input, select_feature_columns


def test_feature_selection_excludes_leakage(dataset_df):
    numeric, categorical = select_feature_columns(dataset_df)
    selected = set(numeric + categorical)
    assert selected
    assert not selected.intersection(EXCLUDED_TRAINING_COLUMNS)


def test_preprocessing_pipeline_fits(dataset_df):
    sample = dataset_df.head(100)
    numeric, categorical = select_feature_columns(sample)
    X = prepare_model_input(sample, numeric, categorical)
    transformed = build_preprocessor(numeric, categorical).fit_transform(X)
    assert transformed.shape[0] == len(sample)


def test_event_normalization_contract():
    row = normalize_event(
        {
            "timestamp": "2026-04-30T10:00:00Z",
            "endpoint": "/api/admin/users",
            "status_code": 403,
            "jwt_claims": {"sub": "user_001", "role": "customer", "jti": "token-1"},
            "expected_role": "admin",
        }
    )
    assert row["endpoint_template"] == "/api/admin/users"
    assert row["jwt_sub"] == "user_001"
    assert row["actual_role"] == "customer"
    assert row["authorization_result"] == "denied"
