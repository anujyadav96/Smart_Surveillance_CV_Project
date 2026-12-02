import requests

from conftest import FAKE_TEXT, REAL_TEXT, register


def test_health(client):
    d = client.get("/api/health").json()
    assert d["status"] == "ok" and d["model_loaded"] is True and d["database"] == "up"


def test_swagger_docs_available(client):
    assert client.get("/docs").status_code == 200 and client.get("/openapi.json").status_code == 200


def test_dashboard_stats_use_real_records(client, auth):
    empty = client.get("/api/dashboard/stats", headers=auth).json()
    assert empty["total"] == 0 and empty["recent"] == []
    for t in (FAKE_TEXT, REAL_TEXT, FAKE_TEXT + " again extra words"):
        client.post("/api/news/analyze", json={"text": t}, headers=auth)
    s = client.get("/api/dashboard/stats", headers=auth).json()
    assert s["total"] == 3 and s["likely_real"] + s["likely_fake"] + s["inconclusive"] == 3
    assert s["model"]["metrics"]["accuracy"] > 0
    c = client.get("/api/dashboard/charts", headers=auth).json()
    assert len(c["daily"]) == 14 and sum(d["count"] for d in c["daily"]) == 3
    assert len(c["monthly"]) == 12 and sum(m["count"] for m in c["monthly"]) == 3
    assert sum(x["value"] for x in c["distribution"]) == 3


def test_dashboard_stats_are_per_user(client, auth):
    client.post("/api/news/analyze", json={"text": FAKE_TEXT}, headers=auth)
    other = register(client, email="o@example.com")
    assert client.get("/api/dashboard/stats", headers={"Authorization": f"Bearer {other['access_token']}"}).json()["total"] == 0


def test_public_stats(client, auth):
    d = client.get("/api/dashboard/public").json()
    assert d["total_users"] == 1 and d["total_analyses"] == 0 and d["model"]["dataset"] == "synthetic-test"


def test_fact_check_not_configured(client, auth):
    d = client.post("/api/fact-check/search", json={"query": "some claim to check"}, headers=auth).json()
    assert d["configured"] is False and d["matches"] == []


class _Resp:
    def __init__(self, payload): self.payload = payload
    def raise_for_status(self): pass
    def json(self): return self.payload


def test_fact_check_matches_and_cache(client, auth, monkeypatch):
    from app.config import settings
    from app.database.mongo import get_db
    from app.services import factcheck_service
    settings.google_factcheck_api_key = "k"
    payload = {"claims": [{"text": "Claim X", "claimant": "Someone", "claimDate": "2026-01-01",
                           "claimReview": [{"publisher": {"name": "CheckOrg"}, "url": "https://c.org/1", "textualRating": "False", "reviewDate": "2026-01-02"}]}]}
    monkeypatch.setattr(factcheck_service.requests, "get", lambda *a, **k: _Resp(payload))
    d = client.post("/api/fact-check/search", json={"query": "Claim X is real"}, headers=auth).json()
    assert d["matches"][0]["source"] == "CheckOrg" and d["matches"][0]["rating"] == "False" and d["message"] is None
    assert get_db().fact_checks.count_documents({}) == 1
    # analysis embeds it too
    a = client.post("/api/news/analyze", json={"text": FAKE_TEXT}, headers=auth).json()
    assert a["fact_check"]["matches"][0]["source"] == "CheckOrg"


def test_fact_check_no_match_and_network_error(client, auth, monkeypatch):
    from app.config import settings
    from app.services import factcheck_service
    settings.google_factcheck_api_key = "k"
    monkeypatch.setattr(factcheck_service.requests, "get", lambda *a, **k: _Resp({}))
    assert client.post("/api/fact-check/search", json={"query": "nothing here at all"}, headers=auth).json()["message"] == "No matching fact-check found"

    def boom(*a, **k): raise requests.ConnectionError()
    monkeypatch.setattr(factcheck_service.requests, "get", boom)
    assert client.post("/api/fact-check/search", json={"query": "nothing here at all"}, headers=auth).json()["error"] is True


def test_admin_authorization(client, auth, admin_auth):
    assert client.get("/api/admin/users", headers=auth).status_code == 403
    assert client.get("/api/admin/stats", headers=auth).status_code == 403
    assert client.get("/api/admin/users").status_code == 401
    assert client.get("/api/admin/users", headers=admin_auth).status_code == 200


def test_admin_stats_and_user_management(client, auth, admin_auth):
    client.post("/api/news/analyze", json={"text": FAKE_TEXT}, headers=auth)
    s = client.get("/api/admin/stats", headers=admin_auth).json()
    assert s["total_users"] == 2 and s["total_analyses"] == 1 and s["model"]["dataset"] == "synthetic-test"
    users = client.get("/api/admin/users", headers=admin_auth).json()
    assert all("hashed_password" not in u for u in users["items"])
    normal = next(u for u in users["items"] if u["role"] == "user")
    assert normal["analysis_count"] == 1
    assert client.patch(f"/api/admin/users/{normal['id']}", json={"role": "admin"}, headers=admin_auth).status_code == 200
    assert client.patch(f"/api/admin/users/{normal['id']}", json={"role": "boss"}, headers=admin_auth).status_code == 422
    me = next(u for u in users["items"] if u["role"] == "admin")
    assert client.delete(f"/api/admin/users/{me['id']}", headers=admin_auth).status_code == 400
    assert client.delete(f"/api/admin/users/{normal['id']}", headers=admin_auth).status_code == 200
    assert client.get("/api/admin/stats", headers=admin_auth).json()["total_analyses"] == 0


def test_rate_limiting(client):
    from app.config import settings
    from app.middleware import rate_limit
    settings.rate_limit_enabled, settings.rate_limit_auth = True, 3
    rate_limit.reset()
    try:
        codes = [client.post("/api/auth/login", json={"email": "a@b.com", "password": "x"}).status_code for _ in range(5)]
        assert codes[:3] == [401, 401, 401] and codes[3:] == [429, 429]
    finally:
        settings.rate_limit_enabled, settings.rate_limit_auth = False, 15


def test_unhandled_errors_do_not_leak(client, auth, monkeypatch):
    from app.services import analysis
    def boom(*a, **k): raise RuntimeError("secret internals")
    monkeypatch.setattr(analysis, "run_analysis", boom)
    from fastapi.testclient import TestClient
    from app.main import app
    quiet = TestClient(app, raise_server_exceptions=False)
    r = quiet.post("/api/news/analyze", json={"text": FAKE_TEXT}, headers=auth)
    assert r.status_code == 500 and "secret" not in r.text
