# API Abuse Forensic Framework

Reusable local Python framework for the research project:

`Pengembangan Framework Forensik API Abuse pada REST Service Menggunakan Korelasi Access Log, JWT Claim, dan Request Sequence Analysis`

The package detects REST API abuse by correlating access log fields, JWT claim validation, object ownership, authorization context, and request sequence behavior. It is designed for defensive SaaS backend or monitoring dashboard integration.

## Architecture

- `AbuseDetector`: loads a trained model and analyzes one event or a dataframe.
- `ModelTrainer`: trains binary and multi-class classifiers from the local dataset.
- `SequenceAnalyzer`: correlates request order, actor identity, token ID, IP, User-Agent, previous endpoint, and request rate.
- `ReportGenerator`: writes markdown, CSV, and confusion matrix reports.
- `ForensicPipeline`: runs end-to-end dataset or event analysis.

Public API:

```python
from api_abuse_forensics import (
    AbuseDetector,
    ModelTrainer,
    ForensicPipeline,
    SequenceAnalyzer,
    ReportGenerator,
)
```

## Dataset

The framework uses only local files under `dataset/`, especially:

```txt
dataset/labeled_api_abuse_dataset.csv
```

The dataset is synthetic lab data. It includes access logs, JWT claims, request sequence fields, object ownership fields, and labels for normal traffic plus API abuse categories such as BOLA/IDOR, BFLA, JWT tampering, replay, endpoint enumeration, rate limit abuse, and data exfiltration patterns.

## Installation

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Tutorial Menjalankan Aplikasi Web Dashboard

Dashboard web berada di folder `web_dashboard/` dan terdiri dari:

- Backend: FastAPI di port `8000`
- Frontend: React + Vite di port `5173`
- Detection engine: package lokal `api_abuse_forensics`

Pastikan perintah dijalankan dari root project:

Install dependency Python:

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pip install -r web_dashboard/backend/requirements.txt
```

Model yang dibutuhkan berada di:

```txt
models/binary_classifier.pkl
models/multiclass_classifier.pkl
```

Jika file model belum ada, latih model terlebih dahulu:

```powershell
python examples/train_binary.py
python examples/train_multiclass.py
```

### 1. Jalankan Backend

Buka terminal pertama:

```powershell
cd web_dashboard\backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Cek backend melalui browser:

```txt
http://127.0.0.1:8000/health
```

### 2. Jalankan Frontend

Buka terminal kedua:

```
npm install
```

```powershell
cd web_dashboard\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Buka dashboard di browser:

```txt
http://127.0.0.1:5173
```

### 3. Menjalankan Framework Tanpa Dashboard

Untuk menjalankan analisis langsung dari script contoh:

```powershell
python examples/analyze_single_event.py
python examples/analyze_dataset.py
```

Untuk menjalankan test:

```powershell
python -m pytest
```

### Scenario Explanation

- `bfla`: a low-privilege user attempts to access admin or staff functionality.
- `bola_idor`: a user attempts to access an object owned by another user.
- `jwt_tampering`: the JWT payload or signature has been modified.
- `jwt_replay`: the same JWT is reused from a different IP address or User-Agent.
- `rate_limit_abuse`: repeated high-frequency requests target a sensitive endpoint.
- `endpoint_enumeration`: many object IDs are requested sequentially to discover valid resources.
- `data_exfiltration_pattern`: many order or invoice records are accessed repeatedly in a sequence.
- `failed_authentication`: a login attempt fails because authentication is unsuccessful.
- `expired_token_usage`: an expired JWT is used in an API request.
- `invalid_token_usage`: a malformed or invalid JWT is used in an API request.

## Train Models

```powershell
python examples/train_binary.py
python examples/train_multiclass.py
```

Or through the CLI:

```powershell
python -m api_abuse_forensics.cli train-binary dataset/labeled_api_abuse_dataset.csv
python -m api_abuse_forensics.cli train-multiclass dataset/labeled_api_abuse_dataset.csv
```

Generated models:

```txt
models/binary_classifier.pkl
models/multiclass_classifier.pkl
```

## Evaluate

```powershell
python -m api_abuse_forensics.cli evaluate --model models/multiclass_classifier.pkl --dataset dataset/labeled_api_abuse_dataset.csv
```

The trainer uses XGBoost as the project classifier and saves models based on weighted F1 and recall evaluation.

## Analyze A Dataset

```powershell
python examples/analyze_dataset.py
```

This writes batch predictions and forensic report files into `reports/`.

## Analyze A Single Event

```powershell
python examples/analyze_single_event.py
```

Example backend integration:

```python
from api_abuse_forensics import AbuseDetector

detector = AbuseDetector("models/multiclass_classifier.pkl")
result = detector.analyze_event({
    "timestamp": "2026-04-30T10:00:00Z",
    "source_ip": "198.51.100.20",
    "user_agent": "Mozilla/5.0",
    "http_method": "GET",
    "endpoint_template": "/api/admin/users",
    "status_code": 403,
    "jwt_claims": {"sub": "user_001", "role": "customer", "jti": "token-123"},
    "expected_role": "admin",
})

payload = result.to_dict()
```

`payload` is JSON-serializable and contains:

```txt
is_abuse
label
risk_score
severity
evidence
recommended_action
model_confidence
```

## SaaS Dashboard Integration

Use realtime mode for request middleware or alerting:

```python
result = detector.analyze_event(request_event)
```

Use batch mode for historical logs:

```python
df_result = detector.analyze_dataframe(access_log_dataframe)
```

The event normalizer accepts nested `jwt_claims` and maps them into model features such as `jwt_sub`, `jwt_role`, `jwt_jti`, `jwt_valid`, `token_age_seconds`, and `is_token_expired`.

## Generated Outputs

```txt
reports/dataset_summary.md
reports/binary_classification_report.md
reports/multiclass_classification_report.md
reports/feature_importance.csv
reports/confusion_matrix_binary.png
reports/confusion_matrix_multiclass.png
reports/forensic_analysis_report.md
reports/forensic_predictions.csv
reports/forensic_timeline.csv
```

## Forensic Evidence Logic

Forensic evidence in this project is the investigation-oriented explanation for why an event is considered API abuse. It is not only the machine learning label. The ML model predicts the likely class, while the forensic rules explain the observable facts that support that prediction.

In the dashboard, this evidence appears in the **Forensic Evidence** panel after running a simulation. In the Python API, it is returned in the `evidence` field:

```python
result = detector.analyze_event(request_event)
print(result.evidence)
```

The evidence is generated by correlating three local data sources:

1. **Access Log**

   Access log fields identify what request happened, where it came from, and how the server responded.

   Example fields:

   ```txt
   timestamp
   source_ip
   http_method
   endpoint_template
   status_code
   response_size
   latency_ms
   authorization_result
   ```

   Example evidence:

   ```txt
   Authentication attempt failed with HTTP 401.
   Endpoint belongs to an administrative function.
   High request rate observed: 360.00 requests per minute.
   ```

2. **JWT Claim**

   JWT claim fields identify the actor, token state, role, token ID, and token validation result without exposing raw JWT tokens.

   Example fields:

   ```txt
   jwt_sub
   jwt_role
   jwt_jti
   jwt_present
   jwt_valid
   jwt_error_reason
   is_token_expired
   ```

   Example evidence:

   ```txt
   JWT was present but invalid because signature_invalid.
   JWT expiration claim indicates the token was expired at request time.
   JWT ID token-123 was reused from another source / another User-Agent.
   ```

3. **Request Sequence**

   Request sequence fields identify whether a single event is part of a suspicious pattern across multiple requests.

   Example fields:

   ```txt
   sequence_index
   previous_endpoint
   next_endpoint
   delta_time_from_previous
   request_rate_per_minute
   sequence_pattern
   sequence_suspicious
   ```

   Example evidence:

   ```txt
   Request sequence contained an abnormal endpoint transition pattern.
   Repeated object endpoint access appeared in the request sequence.
   Sequential object identifier probing was observed with repeated object endpoint requests.
   ```

### Example Evidence: BFLA

For a BFLA simulation where a `customer` user accesses an admin endpoint:

```txt
Actual role customer attempted admin function /api/admin/users requiring admin.
Authorization result was denied.
Request sequence contained an abnormal endpoint transition pattern.
Endpoint belongs to an administrative function.
```

This means the framework found these forensic facts:

- the actor role was `customer`
- the endpoint was `/api/admin/users`
- the expected role was `admin`
- the server denied the request
- the event was part of a suspicious request sequence

### Evidence By Abuse Scenario

| Scenario | Forensic evidence generated |
| --- | --- |
| `bfla` | Role mismatch, admin endpoint access, denied authorization result. |
| `bola_idor` | Actor subject differs from object owner or cross-user object access is flagged. |
| `jwt_tampering` | JWT is present but invalid, especially when the error reason indicates invalid signature or tampering. |
| `jwt_replay` | Same `jwt_jti` is reused from a different source IP or User-Agent context. |
| `expired_token_usage` | JWT expiration claim indicates the token was expired at request time. |
| `invalid_token_usage` | JWT is present but invalid or malformed. |
| `failed_authentication` | Login/authentication endpoint returns HTTP 401 and no valid JWT is associated with the request. |
| `rate_limit_abuse` | High `request_rate_per_minute` is observed. |
| `endpoint_enumeration` | Repeated object endpoint probing, often with 404 responses or sequential object access patterns. |
| `data_exfiltration_pattern` | Many sensitive object endpoints such as orders or invoices are accessed repeatedly in a short sequence. |
| `mass_assignment` | Request context indicates an attempt to modify sensitive fields. |
| `privilege_escalation_attempt` | Low-privilege role attempts privileged method or endpoint. |
| `suspicious_request_sequence` | Endpoint transitions, request rate, or unique endpoint count form an abnormal pattern. |

The output combines:

```txt
predicted label + risk score + severity + forensic evidence + recommended action
```

This makes the result usable for a SaaS monitoring dashboard because the operator can see both the model prediction and the concrete evidence trail behind it.

## Testing

```powershell
python -m pytest
```

## Ethical Limitations

This framework is local-only, defensive, educational, and research-oriented. Do not use it to attack public APIs or systems without permission. Do not feed real credentials, raw JWT tokens, passwords, or personal data into reports. The bundled dataset is synthetic and should not be treated as a complete representation of production API abuse.
