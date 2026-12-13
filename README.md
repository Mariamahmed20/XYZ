# BLIND SPOT — full-stack MVP (v0.1)

A first working conversion of the supplied HTML prototype into a multi-layer application:

- **Frontend:** vanilla HTML, CSS and JavaScript.
- **Backend:** Python + FastAPI.
- **Database:** SQLite via SQLAlchemy.
- **Source inspection:** fetches public HTML pages and extracts readable text plus candidate numbers.
- **Evidence workflow:** every extracted or manually entered item starts as `pending`; a human reviewer can verify or reject it.
- **Accountability dashboard:** computes numeric progress only from verified evidence, and warns that output is not outcome/impact.
- **Audit log:** records creation and review actions.

## 1. Requirements

- Python 3.10+
- Internet connection for installing Python packages and inspecting public source URLs
- A modern browser

## 2. Run locally

Open a terminal in the `blind_spot_project` folder.

### Windows (PowerShell)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

### macOS / Linux

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

The API is at `http://127.0.0.1:8000` and interactive API docs are at `http://127.0.0.1:8000/docs`.

In a second terminal, serve the frontend (do not just double-click the file):

```bash
cd frontend
python -m http.server 5500
```

Open `http://127.0.0.1:5500`.

## 3. Load the Rabies-Free 2030 starter case

Click **Load Rabies-Free 2030 case** in the frontend, or call:

```bash
curl -X POST http://127.0.0.1:8000/api/seed
```

The initial case is based on the supplied HTML prototype. Its five dated vaccination figures are imported as **pending evidence**, not verified facts. The 70% of 10.5 million (= 7,350,000) is stored as an explicit prototype assumption; confirm the target definition and population estimate against primary sources before presenting it as an official target.

## 4. Important API routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET / POST | `/api/promises` | List or create promises |
| POST | `/api/promises/{id}/indicators` | Add activity/output/outcome/impact indicator |
| GET / POST | `/api/evidence` | List or create evidence |
| POST | `/api/discover` | Fetch HTML and return extraction candidates |
| PATCH | `/api/evidence/{id}/review` | Verify / reject / return to pending |
| GET | `/api/dashboard/{promise_id}` | Evidence-aware dashboard calculations |
| GET | `/api/audit` | Recent audit events |

## 5. Data model

- `promises`: public commitment, responsible authority, target, deadline and baseline.
- `indicators`: distinct activity, output, outcome and impact measures.
- `sources`: URL, publisher, source type and original-source attribution.
- `evidence`: claim, value, dates, unit, evidence type and review status.
- `audit_logs`: actions taken in the system.

## 6. Evidence rules implemented

1. No scraped value is automatically verified.
2. A record enters calculations only after a human sets its status to `verified`.
3. A missing report is not stored as zero and is not treated as proof of failure.
4. Multiple outlets repeating one source are not assumed to be independent.
5. Activity/output indicators must not be presented as outcome/impact proof.
6. If there is no verified numeric evidence, progress remains **not calculated**.

## 7. Current MVP limitations (known, not hidden)

- Source discovery is URL-based. It does not search the whole web; add a search provider/API for that next.
- The scraper supports HTML pages only; PDF extraction and JavaScript-rendered pages are not included yet.
- Numeric extraction is a candidate finder, not semantic AI extraction. It does not infer which number belongs to which promise.
- The review UI is a prototype and has no user authentication or role permissions yet.
- Original-source/dependency detection is a field in the data model, not an automated claim graph yet.
- Geographic indicators, automated contradiction alerts, scheduled crawling, report export and multilingual NLP are next milestones.
- CORS is open for local development. Restrict it before deployment.

## 8. Recommended next milestones

1. Add search API integration (Bing/SerpAPI or a curated source list) and source discovery by promise keywords.
2. Add robust date/number extraction and human-confirmable evidence snippets.
3. Detect duplicate/reposted stories and link them to the original statement.
4. Add geographic coverage and contradiction / stale-update alerts.
5. Add authentication, reviewer roles, deployment configuration and automated tests.
6. Validate the generic workflow using a second, unrelated public promise.

**Research note:** imported numbers and source links are inherited from the supplied prototype. This package does not independently re-verify those source pages or their contents.
