# AGENTS.md

## Role

You are an AI coding agent responsible for building a reusable Python framework/library for the research project:

```txt
Pengembangan Framework Forensik API Abuse pada REST Service Menggunakan Korelasi Access Log, JWT Claim, dan Request Sequence Analysis
```

Read `docs/prd.md` first and implement everything according to it.

The goal is not to rebuild the dataset generator. The dataset already exists in this repository under:

```txt
dataset/
```

Your task is to build a framework/library/plugin that can be integrated into a SaaS backend or monitoring dashboard to detect API abuse using the provided dataset.

## Core Product Concept

Assume a user owns a SaaS application with:

- REST API service
- access logs
- JWT authentication
- backend dashboard for monitoring

Your framework/library must be installable and usable by that SaaS application to detect anomalous API abuse by correlating:

1. Access Log
2. JWT Claim
3. Request Sequence Analysis

The framework should provide:

- model training
- model evaluation
- event-level prediction
- batch CSV analysis
- forensic evidence generation
- report generation
- CLI commands
- clean Python API

## Main Instruction

Build a Python package named:

```txt
api_abuse_forensics
```

The package must expose these public classes:

```python
from api_abuse_forensics import (
    AbuseDetector,
    ModelTrainer,
    ForensicPipeline,
    SequenceAnalyzer,
    ReportGenerator,
)
```

The framework must use the dataset in:

```txt
dataset/labeled_api_abuse_dataset.csv
```

Do not create a new synthetic dataset generator unless explicitly needed for tests.

## Required Tech Stack

Use:

```txt
Python 3.11+
pandas
numpy
scikit-learn
xgboost
matplotlib
seaborn
joblib
pytest
```

Optional:

```txt
typer
rich
```

Do not use:

```txt
TensorFlow
PyTorch
Spark
SQLite
PostgreSQL
MySQL
MongoDB
Supabase
Firebase
cloud services
external APIs
real production logs
```

## Dataset Rules

Use only local files from:

```txt
dataset/
```

Primary file:

```txt
dataset/labeled_api_abuse_dataset.csv
```

Supporting files:

```txt
dataset/dataset_metadata.json
dataset/label_dictionary.md
dataset/README.md
dataset/forensic_event_timeline.csv
dataset/jwt_claim_log.csv
dataset/request_sequence_log.csv
dataset/raw_access_log.csv
```

Before implementing training, read:

```txt
dataset/README.md
dataset/label_dictionary.md
dataset/dataset_metadata.json
```

## Labels

Support all labels:

```txt
normal
failed_authentication
expired_token_usage
invalid_token_usage
jwt_tampering
jwt_replay
bola_idor
bfla
rate_limit_abuse
endpoint_enumeration
mass_assignment
privilege_escalation_attempt
suspicious_request_sequence
data_exfiltration_pattern
```

## Required Project Structure

Create this structure:

```txt
api-abuse-forensic-framework/
├── api_abuse_forensics/
│   ├── __init__.py
│   ├── types.py
│   ├── config.py
│   ├── data_loader.py
│   ├── preprocessing.py
│   ├── feature_builder.py
│   ├── sequence_analyzer.py
│   ├── jwt_analyzer.py
│   ├── detector.py
│   ├── trainer.py
│   ├── evaluator.py
│   ├── timeline.py
│   ├── report.py
│   └── cli.py
├── examples/
│   ├── train_binary.py
│   ├── train_multiclass.py
│   ├── analyze_dataset.py
│   └── analyze_single_event.py
├── models/
│   └── .gitkeep
├── reports/
│   └── .gitkeep
├── tests/
│   ├── test_data_loader.py
│   ├── test_preprocessing.py
│   ├── test_trainer.py
│   ├── test_detector.py
│   └── test_sequence_analyzer.py
├── requirements.txt
├── pyproject.toml
└── README.md
```

If you are implementing inside an existing repository, keep changes scoped and do not delete the existing dataset.

## Required Public API

### AbuseDetector

Must support:

```python
detector = AbuseDetector(model_path="models/multiclass_classifier.pkl")
result = detector.analyze_event(event)
df_result = detector.analyze_dataframe(df)
```

`analyze_event` must return a JSON-serializable object or dataclass with:

```txt
is_abuse
label
risk_score
severity
evidence
recommended_action
model_confidence
```

### ModelTrainer

Must support:

```python
trainer = ModelTrainer()
trainer.train_binary("dataset/labeled_api_abuse_dataset.csv")
trainer.train_multiclass("dataset/labeled_api_abuse_dataset.csv")
```

It must save:

```txt
models/binary_classifier.pkl
models/multiclass_classifier.pkl
```

### ForensicPipeline

Must support:

```python
pipeline = ForensicPipeline()
pipeline.run_dataset_analysis("dataset/labeled_api_abuse_dataset.csv", "reports")
```

### SequenceAnalyzer

Must support event sequence correlation using:

```txt
jwt_sub
jwt_jti
simulated_source_ip or source_ip
user_agent
timestamp
endpoint_template
```

### ReportGenerator

Must generate Markdown and CSV outputs into:

```txt
reports/
```

## CLI Requirements

Provide CLI commands through either `typer` or `argparse`.

Required commands:

```powershell
api-abuse train-binary dataset/labeled_api_abuse_dataset.csv
api-abuse train-multiclass dataset/labeled_api_abuse_dataset.csv
api-abuse evaluate --model models/multiclass_classifier.pkl --dataset dataset/labeled_api_abuse_dataset.csv
api-abuse analyze-csv dataset/labeled_api_abuse_dataset.csv --model models/multiclass_classifier.pkl
api-abuse report --output reports/
```

If entry points are not configured yet, provide equivalent module commands:

```powershell
python -m api_abuse_forensics.cli train-binary dataset/labeled_api_abuse_dataset.csv
```

## Feature Selection Rules

Use these numeric features when present:

```txt
status_code
response_size
latency_ms
token_age_seconds
sequence_index
delta_time_from_previous
request_rate_per_minute
```

Use these categorical features when present:

```txt
http_method
endpoint_template
authorization_present
jwt_present
jwt_valid
jwt_role
jwt_error_reason
is_token_expired
previous_endpoint
next_endpoint
sequence_pattern
object_type
is_cross_user_object_access
expected_role
actual_role
authorization_result
abuse_category
abuse_subcategory
severity
```

Do not use these columns as training features:

```txt
event_id
request_id
sequence_id
timestamp
actual_client_ip
simulated_source_ip
jwt_raw_hash
jwt_jti
scenario_name
suggested_label
manual_label
label
evidence_reason
```

`label` is the target only.

## Model Requirements

Implement only:

```txt
XGBoost Classifier
```

Train and evaluate:

1. Binary model: `normal` vs `abnormal`
2. Multi-class model: original `label`

Use:

```txt
train_test_split
stratify=y
ColumnTransformer
OneHotEncoder
SimpleImputer
Pipeline
classification_report
confusion_matrix
```

Save models using:

```txt
joblib
```

## Report Requirements

Generate:

```txt
reports/dataset_summary.md
reports/binary_classification_report.md
reports/multiclass_classification_report.md
reports/feature_importance.csv
reports/confusion_matrix_binary.png
reports/confusion_matrix_multiclass.png
reports/forensic_analysis_report.md
```

Reports must explain:

- dataset size
- label distribution
- normal vs abnormal distribution
- model metrics
- confusion matrix interpretation
- important features
- forensic interpretation of access log, JWT claim, and request sequence correlation

## Forensic Evidence Rules

Generate evidence using explicit logic, not only model prediction.

Examples:

### BFLA

If:

```txt
actual_role != expected_role
endpoint_template contains /admin
status_code is 401 or 403
```

Evidence should mention role mismatch and admin function access.

### BOLA / IDOR

If:

```txt
is_cross_user_object_access == true
jwt_sub != object_owner_id
```

Evidence should mention actor, object, and owner.

### JWT Abuse

If:

```txt
jwt_present == true
jwt_valid == false
```

Evidence should mention invalid JWT and `jwt_error_reason`.

### Rate Limit / Exfiltration

If:

```txt
request_rate_per_minute is high
many object endpoints are accessed in a sequence
```

Evidence should mention high request rate and repeated object access.

## Event Input Contract

For SaaS integration, support a request event dictionary with fields like:

```python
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
        "aud": "api-abuse-dataset"
    },
    "object_id_accessed": "",
    "object_owner_id": "",
    "expected_role": "admin"
}
```

The framework must normalize this event into model features.

## Example Scripts

Create runnable examples:

### examples/train_binary.py

Trains binary model and writes reports.

### examples/train_multiclass.py

Trains multi-class model and writes reports.

### examples/analyze_dataset.py

Loads `dataset/labeled_api_abuse_dataset.csv`, runs model prediction, and writes forensic analysis output.

### examples/analyze_single_event.py

Shows how a SaaS backend/dashboard would call the library for one event.

## Testing Requirements

Create pytest tests for:

- dataset loading
- expected columns
- feature selection
- preprocessing pipeline
- binary model training
- multi-class model training
- model save/load
- event normalization
- single event prediction
- dataframe prediction
- evidence generation
- sequence analyzer behavior

Tests must run with:

```powershell
python -m pytest
```

After coding changes are complete, always run the automated test suite.

Always perform manual testing for the affected commands or examples, and fix every error until the manual test succeeds.

## Documentation Requirements

Create README explaining:

1. what the framework does
2. how it relates to the research title
3. how access log, JWT claim, and request sequence are correlated
4. how to install the library
5. how to train the models
6. how to evaluate the models
7. how to analyze a dataset
8. how to analyze a single event
9. how a SaaS dashboard can integrate it
10. generated outputs
11. ethical limitations

## Safety Rules

This framework is defensive and local-only.

Do not:

- call public APIs
- attack real services
- include real credentials
- use real personal data
- leak JWT secrets
- store raw JWT tokens in reports
- store raw passwords

## Completion Criteria

Do not stop after writing code.

After implementation:

1. Install dependencies.
2. Train binary model.
3. Train multi-class model.
4. Generate reports.
5. Run single-event example.
6. Run dataset analysis example.
7. Run tests.
8. Fix all errors.

The task is complete only when these commands succeed:

```powershell
python examples/train_binary.py
python examples/train_multiclass.py
python examples/analyze_dataset.py
python examples/analyze_single_event.py
python -m pytest
```

## Final Answer Expected From AI Agent

When done, summarize:

- files created
- package API
- training results
- reports generated
- test result
- how to use the framework in a SaaS dashboard/backend
