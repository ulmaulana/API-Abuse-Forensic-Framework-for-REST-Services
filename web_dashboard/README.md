# API Abuse Forensics Web Dashboard

Local web dashboard for simulating and monitoring REST API abuse detection with the existing `api_abuse_forensics` Python package.

## Stack

- Backend: FastAPI, Uvicorn, Pydantic
- Frontend: React, Vite, Tailwind CSS, Lucide React
- Detection engine: local `api_abuse_forensics` package
- Artifacts: local `dataset/`, `models/`, and `reports/`

## Tutorial Menjalankan Aplikasi

Gunakan dua terminal PowerShell: satu untuk backend dan satu untuk frontend.

From the repository root:

```powershell
cd "C:\Users\Maulana\Pictures\Matkul IF\Semester 6\Digital Forensics (JKF)\UAS\Framework Deteksi API Abuse"
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pip install -r web_dashboard/backend/requirements.txt
```

Jika model belum tersedia di folder `models/`, jalankan training terlebih dahulu:

```powershell
python examples/train_binary.py
python examples/train_multiclass.py
```

## Run Backend

Terminal pertama:

```powershell
cd web_dashboard/backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health check:

```txt
http://127.0.0.1:8000/health
```

## Run Frontend

Terminal kedua, dari root project:

```powershell
cd web_dashboard/frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

```txt
http://127.0.0.1:5173
```

## Scenario Explanation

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

## Main Features

- Overview metrics for normal and abnormal API events
- API abuse scenario simulation
- Access log viewer
- JWT claim viewer without raw token exposure
- Request sequence analysis viewer
- Detection result panel with label, risk score, severity, evidence, and recommended action
- Local report browser for generated Markdown and CSV reports

## Important Notes

The dashboard is local-only and defensive. It does not attack real services, call external APIs, or display raw JWT tokens.
