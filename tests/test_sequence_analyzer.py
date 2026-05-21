import pandas as pd

from api_abuse_forensics import SequenceAnalyzer


def test_sequence_analyzer_correlates_event_history():
    analyzer = SequenceAnalyzer(rate_window_seconds=60)
    first = analyzer.correlate_event(
        {
            "timestamp": "2026-04-30T10:00:00Z",
            "source_ip": "198.51.100.20",
            "user_agent": "pytest",
            "endpoint_template": "/api/profile",
            "jwt_claims": {"sub": "user_001", "jti": "token-1", "role": "customer"},
        }
    )
    second = analyzer.correlate_event(
        {
            "timestamp": "2026-04-30T10:00:10Z",
            "source_ip": "198.51.100.20",
            "user_agent": "pytest",
            "endpoint_template": "/api/orders/order_1",
            "jwt_claims": {"sub": "user_001", "jti": "token-1", "role": "customer"},
        }
    )
    assert first["sequence_index"] == 1
    assert second["sequence_index"] == 2
    assert second["previous_endpoint"] == "/api/profile"
    assert second["request_rate_per_minute"] >= 2


def test_sequence_analyzer_dataframe():
    df = pd.DataFrame(
        [
            {"timestamp": "2026-04-30T10:00:00Z", "jwt_sub": "u1", "jwt_jti": "t1", "source_ip": "ip", "user_agent": "ua", "endpoint_template": "/api/profile"},
            {"timestamp": "2026-04-30T10:00:05Z", "jwt_sub": "u1", "jwt_jti": "t1", "source_ip": "ip", "user_agent": "ua", "endpoint_template": "/api/orders/1"},
        ]
    )
    analyzed = SequenceAnalyzer().analyze_dataframe(df)
    assert analyzed.iloc[1]["previous_endpoint"] == "/api/profile"
    assert analyzed.iloc[1]["sequence_index"] == 2


def test_sequence_analyzer_detects_jwt_replay_context_change():
    analyzer = SequenceAnalyzer(rate_window_seconds=60)
    analyzer.correlate_event(
        {
            "timestamp": "2026-04-30T10:00:00Z",
            "source_ip": "198.51.100.20",
            "user_agent": "browser",
            "endpoint_template": "/api/profile",
            "jwt_claims": {"sub": "user_001", "jti": "token-replay", "role": "customer"},
        }
    )
    replay = analyzer.correlate_event(
        {
            "timestamp": "2026-04-30T10:00:05Z",
            "source_ip": "203.0.113.55",
            "user_agent": "curl",
            "endpoint_template": "/api/profile",
            "jwt_claims": {"sub": "user_001", "jti": "token-replay", "role": "customer"},
        }
    )
    assert replay["jwt_replay_detected"] is True
    assert replay["jwt_replay_previous_source_ip"] == "198.51.100.20"
