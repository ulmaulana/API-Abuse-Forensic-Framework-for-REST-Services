import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api_abuse_forensics import AbuseDetector


if __name__ == "__main__":
    detector = AbuseDetector(model_path="models/multiclass_classifier.pkl")
    result = detector.analyze_event(
        {
            "timestamp": "2026-04-30T10:00:00Z",
            "source_ip": "198.51.100.20",
            "user_agent": "Mozilla/5.0",
            "http_method": "GET",
            "endpoint": "/api/admin/users",
            "endpoint_template": "/api/admin/users",
            "status_code": 403,
            "response_size": 512,
            "latency_ms": 32.4,
            "jwt_claims": {
                "sub": "user_001",
                "role": "customer",
                "scope": "read:profile",
                "jti": "token-123",
                "iat": 1770000000,
                "exp": 1770003600,
                "iss": "api-abuse-lab",
                "aud": "api-abuse-dataset",
            },
            "object_id_accessed": "",
            "object_owner_id": "",
            "expected_role": "admin",
        }
    )
    print(result.to_dict())
