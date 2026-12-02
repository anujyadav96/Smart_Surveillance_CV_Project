# Fake News Detector

AI-powered web platform that classifies news text, article links and screenshots as **Likely Real**, **Likely Fake** or **Inconclusive**, explains the result, and keeps a private analysis history.

> **Important:** the model classifies *writing patterns* learned from a labelled dataset. It does **not** verify facts. Confidence is a model score, not the probability that a story is true.

## Features
- Text, URL (SSRF-protected) and screenshot (Tesseract OCR, editable) analysis
- Verdict, confidence, influential words (from model weights), sentiment, language indicators, source status
- Optional Google Fact Check Tools lookup ("No matching fact-check found" is never treated as "false")
- Dashboard (Recharts) and admin panel, all numbers computed from database records
- History with search, classification/date filters, pagination, delete
- PDF report download
- JWT auth, bcrypt hashing, protected + admin routes, forgot/reset password, rate limiting
- Dark/light mode, responsive, toasts, skeleton loaders, empty/error states, animated transitions

## Tech stack
React, Vite, Tailwind CSS v4, React Router, Axios, Recharts, Framer Motion, React Icons | FastAPI, Pydantic, PyMongo, PyJWT, bcrypt, ReportLab | scikit-learn, NLTK, pandas, NumPy | MongoDB (Atlas) | Tesseract OCR.

## Architecture
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start (Windows PowerShell)

Prerequisites: Python 3.10+, Node 18+, Git, a MongoDB (local or free Atlas cluster), and [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) for screenshot OCR.

```powershell
cd FAKE-NEWS-DETECTOR
.\scripts\setup.ps1          # creates venv, installs backend + frontend deps, copies .env files
```
If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 1. Configure the backend
Edit `backend\.env`:
```
MONGODB_URI=<your connection string>     # Atlas: Database > Connect > Drivers
JWT_SECRET=<long random string>          # python -c "import secrets; print(secrets.token_urlsafe(48))"
ADMIN_EMAIL=<your email>                 # the account that registers with this email becomes admin
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe   # only if tesseract is not on PATH
GOOGLE_FACTCHECK_API_KEY=                # optional
```

### 2. Train the model (required once)
The trained model is **not** included. Download a dataset from Kaggle into `ml_model\dataset\`:
- *Fake and Real News Dataset* -> `Fake.csv`, `True.csv` (default), or
- *WELFake* -> `WELFake_Dataset.csv`

```powershell
.\venv\Scripts\Activate.ps1
cd ml_model
python train.py --dataset kaggle --data-path dataset
python evaluate.py --dataset kaggle --data-path dataset     # classification report + confusion_matrix.png
# WELFake:  python train.py --dataset welfake --data-path dataset\WELFake_Dataset.csv
```
`train.py` cleans the data, splits it (seed 42, stratified), trains Logistic Regression, Naive Bayes and Passive Aggressive (TF-IDF fitted on training data only), compares accuracy/precision/recall/F1/confusion matrix, and saves the best model by macro-F1 to `ml_model\models\model.joblib` plus `metrics.json`.

Check the WELFake label direction on a few rows (`--welfake-fake-label`, default 1 = fake); its documentation and the data have been reported to disagree.

### 3. Run
```powershell
# terminal 1 - backend  (http://localhost:8000, Swagger at /docs)
cd backend
..\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000

# terminal 2 - frontend (http://localhost:5173)
cd frontend
npm run dev
```
Open http://localhost:5173, sign up, and analyse some news. `GET /api/health` shows database and model status.

### 4. Tests
```powershell
.\venv\Scripts\Activate.ps1
pytest                    # backend + ML (uses an in-memory DB and a tiny synthetic model)
cd frontend; npm test     # frontend unit tests
```

## API
Interactive docs: `/docs` (Swagger) and `/redoc`.

| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | returns JWT |
| GET/PUT | `/api/auth/profile` | |
| POST | `/api/auth/change-password`, `/forgot-password`, `/reset-password` | |
| POST | `/api/news/analyze` | `{headline?, text}` |
| POST | `/api/news/analyze-url` | `{url}` |
| POST | `/api/news/analyze-image` | multipart `file`; `extract_only=true` (default) returns OCR text only |
| GET | `/api/news/history` | `page, page_size, q, classification, date_from, date_to` |
| GET/DELETE | `/api/news/history/{id}` | owner only |
| GET | `/api/news/history/{id}/report` | PDF |
| GET | `/api/dashboard/stats`, `/charts`, `/public` | |
| POST | `/api/fact-check/search` | `{query}` |
| GET | `/api/admin/users`, `/api/admin/stats` | admin only |
| PATCH/DELETE | `/api/admin/users/{id}` | admin only |
| GET | `/api/health` | |

## Database
Collections: `users`, `news_analysis`, `fact_checks`, `password_resets`.

## Security notes
bcrypt password hashing, JWT, per-IP rate limits (in-memory: use Redis if you run several instances), file type/size/content validation, URL validation with private-IP blocking and per-redirect re-checks, secrets only in `.env`. Residual risk: a DNS-rebinding race between URL validation and connection is not fully closed.

## Deployment
**Database:** create a free MongoDB Atlas cluster, add a database user, allow your backend's IP (or 0.0.0.0/0 for a demo), copy the connection string.

**Backend (Render or Railway):** push to GitHub. The included `Dockerfile` installs Tesseract. On Render use `render.yaml` ("New + > Blueprint"); set `MONGODB_URI`, `CORS_ORIGINS` (your Vercel URL), `FRONTEND_URL`, `ADMIN_EMAIL`. Commit `ml_model/models/model.joblib` (it is not git-ignored) so the container has a model. Health check path: `/api/health`.

**Frontend (Vercel):** import the repo, set *Root Directory* to `frontend`, add env var `VITE_API_URL=https://<your-backend-url>`. `vercel.json` handles SPA routing.

Password-reset e-mails are not sent (no mail provider); in `ENVIRONMENT=development` the reset link is shown on screen, in production it is only logged.

## Limitations and responsible use
- Trained on one dataset; accuracy on other topics, years or outlets can be far lower than the reported test score. The Kaggle set has well-known publisher artefacts (e.g. "(Reuters)"), which this project strips, but dataset bias remains.
- The model cannot check facts and can be wrong. Do not use it to accuse people or publishers.
- Heuristic language indicators are simple rules and are not used by the model.
- The source-verification card reports only the domain and HTTPS status; there is no publisher-credibility database.

## Future improvements
DistilBERT + SHAP explanations, Hindi/multilingual support, e-mail delivery for resets, Redis rate limiting, browser extension, publisher credibility data.
