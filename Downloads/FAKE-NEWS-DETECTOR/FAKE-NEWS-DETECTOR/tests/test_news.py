from conftest import FAKE_TEXT, REAL_TEXT, register


def test_analyze_text_saves_result(client, auth):
    r = client.post("/api/news/analyze", json={"headline": "Test headline", "text": FAKE_TEXT}, headers=auth)
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["prediction"] in ("Likely Fake", "Likely Real", "Inconclusive")
    assert 0 <= d["confidence"] <= 100 and d["keywords"] and d["model_version"] == "v-test"
    assert d["source_verification"]["status"] == "Source unknown"
    assert d["fact_check"]["configured"] is False  # key missing -> not claiming anything
    assert client.get(f"/api/news/history/{d['id']}", headers=auth).json()["id"] == d["id"]


def test_validation_errors(client, auth):
    assert client.post("/api/news/analyze", json={"text": "too short"}, headers=auth).status_code == 422
    assert client.post("/api/news/analyze", json={"text": "x" * 60001}, headers=auth).status_code == 422
    assert client.post("/api/news/analyze", json={}, headers=auth).status_code == 422
    assert client.post("/api/news/analyze", json={"text": "the and of to be is it " * 5}, headers=auth).status_code == 422


def test_analyze_requires_auth(client):
    assert client.post("/api/news/analyze", json={"text": FAKE_TEXT}).status_code == 401


def test_pattern_and_sentiment_indicators(client, auth):
    text = "SHOCKING!!! You won't believe this cover-up. Share before it's deleted! " + FAKE_TEXT
    d = client.post("/api/news/analyze", json={"text": text}, headers=auth).json()
    names = {p["pattern"] for p in d["suspicious_patterns"]}
    assert {"Clickbait phrasing", "Urgent sharing demands", "Conspiracy framing", "Heavy exclamation use"} <= names
    assert d["sentiment"]["label"] in ("Positive", "Negative", "Neutral")


def test_history_search_filter_pagination_delete(client, auth):
    for t in (FAKE_TEXT, REAL_TEXT, FAKE_TEXT + " extra words here"):
        client.post("/api/news/analyze", json={"text": t}, headers=auth)
    h = client.get("/api/news/history?page_size=2", headers=auth).json()
    assert h["total"] == 3 and len(h["items"]) == 2 and h["pages"] == 2
    assert client.get("/api/news/history?q=ministry", headers=auth).json()["total"] == 1
    assert client.get("/api/news/history?classification=Inconclusive", headers=auth).json()["total"] >= 0
    assert client.get("/api/news/history?classification=Bogus", headers=auth).status_code == 422
    assert client.get("/api/news/history?date_from=2999-01-01", headers=auth).json()["total"] == 0
    assert client.get("/api/news/history?date_from=notadate", headers=auth).status_code == 422
    item = h["items"][0]["id"]
    assert client.delete(f"/api/news/history/{item}", headers=auth).status_code == 200
    assert client.get(f"/api/news/history/{item}", headers=auth).status_code == 404


def test_history_is_private_per_user(client, auth):
    d = client.post("/api/news/analyze", json={"text": FAKE_TEXT}, headers=auth).json()
    other = register(client, email="other@example.com")
    h = {"Authorization": f"Bearer {other['access_token']}"}
    assert client.get(f"/api/news/history/{d['id']}", headers=h).status_code == 404
    assert client.delete(f"/api/news/history/{d['id']}", headers=h).status_code == 404
    assert client.get("/api/news/history", headers=h).json()["total"] == 0


def test_bad_ids(client, auth):
    assert client.get("/api/news/history/not-an-id", headers=auth).status_code == 404


def test_pdf_report(client, auth):
    d = client.post("/api/news/analyze", json={"headline": "Ünïcode <b>head</b>", "text": REAL_TEXT}, headers=auth).json()
    r = client.get(f"/api/news/history/{d['id']}/report", headers=auth)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")


def test_model_missing_returns_503(client, auth):
    from app.config import settings
    from app.services import ml_service
    settings.model_path = "/nonexistent/model.joblib"
    ml_service.reset_predictor()
    r = client.post("/api/news/analyze", json={"text": FAKE_TEXT}, headers=auth)
    assert r.status_code == 503 and "trained" in r.json()["detail"]
    assert client.get("/api/health").json()["model_loaded"] is False
