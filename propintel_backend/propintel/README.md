# PropIntel Backend

Production-ready Django backend — a unified API platform that routes requests to modular services for land/property intelligence in Maharashtra.

---

## Architecture

```
Client (React / Mobile / Script)
        ↓
POST /api/v1/process/
        ↓
Serializer validation
        ↓
Dispatcher  →  module.action registry
        ↓
Service layer (business logic)
        ↓
Module execution (scraper / risk_engine / ai / …)
        ↓
Standard JSON response
```

### Standard request
```json
{
  "module": "scraper",
  "action": "fetch_712",
  "params": {
    "district": "1",
    "taluka":   "5",
    "village":  "23",
    "survey_number": "123/1A"
  }
}
```

### Standard response
```json
{
  "status":  "success",
  "message": "scraper.fetch_712 executed successfully.",
  "data":    { "..." },
  "errors":  null
}
```

---

## Project structure

```
propintel/
├── propintel/          Django project (settings, urls, wsgi)
├── api/                Entry-point views, serializers, urls
├── router/             Dispatcher registry + RouterConfig
├── modules/
│   ├── scraper/        Bhulekh (7/12) + IGR scrapers
│   ├── risk_engine/    Scoring engine + rules
│   ├── ai/             STT / translation / TTS stubs
│   ├── auth/           JWT auth, register, me
│   ├── logging_module/ Audit logging
│   ├── file_handling/  Upload validation
│   └── notification/   WhatsApp / Email / SMS
├── core/               utils, exceptions, middleware
├── tests/              pytest test suite
├── seed_data/          Sample JSON for local testing
└── scripts/            setup.sh, run_risk_test.py
```

---

## Setup

```bash
git clone <repo>
cd propintel
bash scripts/setup.sh
```

Or manually:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # edit SECRET_KEY and DB_* values
mkdir -p logs
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

---

## API endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET`  | `/api/v1/health/` | None | Uptime check |
| `POST` | `/api/v1/auth/register/` | None | Create account |
| `POST` | `/api/v1/auth/token/` | None | Obtain JWT tokens |
| `POST` | `/api/v1/auth/token/refresh/` | None | Refresh access token |
| `GET`  | `/api/v1/auth/me/` | JWT | Current user profile |
| `POST` | `/api/v1/process/` | JWT | **Main entry point — all modules** |
| `GET`  | `/api/v1/registry/` | JWT (admin) | Dispatcher registry |

---

## Available modules and actions

| Module | Action | Description |
|--------|--------|-------------|
| `scraper` | `fetch_712` | Fetch 7/12 extract from Bhulekh |
| `scraper` | `get_districts` | List all Bhulekh districts |
| `scraper` | `get_talukas` | List talukas for a district |
| `scraper` | `get_villages` | List villages for district + taluka |
| `scraper` | `fetch_igr` | Fetch IGR registration data (stub) |
| `scraper` | `search_igr_document` | Search IGR by doc number (stub) |
| `risk_engine` | `calculate` | Run full risk scoring |
| `risk_engine` | `describe_rules` | List all scoring rules |
| `ai` | `speech_to_text` | Transcribe audio (stub) |
| `ai` | `translate` | Marathi ↔ English (stub) |
| `ai` | `text_to_speech` | Synthesise audio (stub) |
| `ai` | `extract_document` | Extract data from scanned doc (stub) |
| `auth` | `whoami` | Return caller identity |
| `logging_module` | `log_event` | Persist audit event |
| `logging_module` | `get_logs` | Retrieve logs (admin) |
| `file_handling` | `upload` | Validate uploaded file |
| `file_handling` | `get_info` | Get file metadata |
| `notification` | `send_whatsapp` | Send WhatsApp via Twilio |
| `notification` | `send_email` | Send email via Django backend |
| `notification` | `send_sms` | Send SMS (stub) |

---

## Adding a new module

1. Create `modules/<name>/services.py`
2. Decorate each handler:
   ```python
   from router.dispatcher import dispatcher

   @dispatcher.register("my_module", "my_action")
   def handle_my_action(params: dict) -> dict:
       ...
       return {"result": "..."}
   ```
3. Add the import to `router/apps.py` `ready()`:
   ```python
   _safe_import("modules.my_module.services", "my_module")
   ```
4. Add `"modules.my_module"` to `INSTALLED_APPS` in settings.

No other core files change.

---

## Running tests

```bash
pytest                        # all tests
pytest tests/test_dispatcher.py -v
pytest tests/test_risk_engine.py -v
pytest tests/test_api.py -v
```

## Quick risk engine smoke test (no server needed)

```bash
python scripts/run_risk_test.py
```

---

## Risk scoring rules

| Rule ID | Description | Weight |
|---------|-------------|--------|
| `MISSING_OWNER_NAME` | Owner name absent | 20 |
| `ENCUMBRANCE_PRESENT` | Property has a charge | 30 |
| `MULTIPLE_OWNERS` | More than one owner | 15 |
| `AREA_MISMATCH` | >10% area discrepancy | 25 |
| `PENDING_LITIGATION` | Active court case | 40 |
| `RECENT_TRANSFER` | Transferred within 6 months | 20 |
| `NO_IGR_RECORD` | Not found in IGR | 35 |
| `GOVT_ACQUISITION` | Under government acquisition | 50 |

Score = `triggered_weight / total_weight × 100`, capped at 100.

| Score | Level |
|-------|-------|
| 0–30 | LOW |
| 31–60 | MEDIUM |
| 61–85 | HIGH |
| 86–100 | CRITICAL |
