# Architecture

```mermaid
flowchart LR
  U[User browser<br/>React + Vite + Tailwind] -- Axios / JWT --> API[FastAPI backend]
  API --> ML[ml_model.predict<br/>TF-IDF + classifier]
  API --> DB[(MongoDB Atlas)]
  API --> OCR[Tesseract OCR]
  API --> URL[URL fetcher<br/>SSRF protected]
  API --> FC[Google Fact Check API]
  TR[train.py / evaluate.py] -- model.joblib + metrics.json --> ML
```

## Request flow for one analysis
1. Frontend sends text / URL / screenshot to `/api/news/analyze*` with a JWT.
2. Backend validates input, (URL: fetches + extracts article; image: OCR).
3. `ml_model.predict.Predictor` cleans the text with the **same** `clean_text` used in training, vectorises with the saved TF-IDF and scores with the saved classifier.
4. Keyword explanations = TF-IDF value x learned coefficient (or NB log-probability difference). Nothing is invented.
5. Heuristic language indicators and VADER sentiment are added (shown separately; not used by the model).
6. Optional Google Fact Check lookup. "No match" is never treated as "false".
7. The result is stored in MongoDB (`news_analysis`) for the owning user only.

## Folders
| Path | Purpose |
|---|---|
| `backend/app/routes` | REST endpoints (auth, news, dashboard, fact-check, admin) |
| `backend/app/services` | ML wrapper, URL fetch, OCR, fact-check, PDF, analysis pipeline, security |
| `backend/app/middleware` | JWT dependencies and rate limiter |
| `backend/app/database` | MongoDB client, indexes, serialisation |
| `ml_model/` | `preprocess.py`, `train.py`, `evaluate.py`, `predict.py`, saved model |
| `frontend/src` | pages, components, layouts, context (auth/theme/toast), services |
| `tests/` | pytest suite for ML, API, auth, URL, OCR, DB, errors |

## MongoDB collections
`users`, `news_analysis`, `fact_checks` (cache of looked-up claims), `password_resets` (hashed single-use tokens).
