from conftest import register


def test_register_login_profile(client):
    data = register(client)
    assert data["user"]["role"] == "user" and "hashed_password" not in data["user"]
    r = client.post("/api/auth/login", json={"email": "user@example.com", "password": "Passw0rdX"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    p = client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
    assert p.status_code == 200 and p.json()["email"] == "user@example.com"


def test_password_is_hashed_in_db(client):
    from app.database.mongo import get_db
    register(client)
    stored = get_db().users.find_one({"email": "user@example.com"})["hashed_password"]
    assert stored != "Passw0rdX" and stored.startswith("$2")


def test_duplicate_email_rejected(client):
    register(client)
    r = client.post("/api/auth/register", json={"name": "Other", "email": "USER@example.com", "password": "Passw0rdX"})
    assert r.status_code == 409


def test_weak_password_and_bad_email_rejected(client):
    assert client.post("/api/auth/register", json={"name": "Abc", "email": "a@b.com", "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={"name": "Abc", "email": "a@b.com", "password": "onlyletters"}).status_code == 422
    assert client.post("/api/auth/register", json={"name": "Abc", "email": "not-an-email", "password": "Passw0rdX"}).status_code == 422


def test_wrong_password(client):
    register(client)
    r = client.post("/api/auth/login", json={"email": "user@example.com", "password": "WrongPass1"})
    assert r.status_code == 401
    r2 = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "WrongPass1"})
    assert r.json()["detail"] == r2.json()["detail"]


def test_protected_routes_need_token(client):
    assert client.get("/api/auth/profile").status_code == 401
    assert client.get("/api/auth/profile", headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert client.get("/api/news/history").status_code == 401


def test_admin_role_assigned_by_env_email(client):
    assert register(client, email="admin@example.com")["user"]["role"] == "admin"


def test_update_profile_and_change_password(client, auth):
    assert client.put("/api/auth/profile", json={"name": "New Name"}, headers=auth).json()["name"] == "New Name"
    assert client.post("/api/auth/change-password", json={"current_password": "bad", "new_password": "NewPass123"}, headers=auth).status_code == 400
    assert client.post("/api/auth/change-password", json={"current_password": "Passw0rdX", "new_password": "NewPass123"}, headers=auth).status_code == 200
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "NewPass123"}).status_code == 200


def test_forgot_and_reset_password_flow(client):
    register(client)
    r = client.post("/api/auth/forgot-password", json={"email": "user@example.com"})
    link = r.json()["dev_reset_link"]
    token = link.split("token=")[1]
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": "Brand1New9"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "Brand1New9"}).status_code == 200
    # single use
    assert client.post("/api/auth/reset-password", json={"token": token, "new_password": "Another1Pass"}).status_code == 400


def test_forgot_password_does_not_reveal_unknown_email(client):
    r = client.post("/api/auth/forgot-password", json={"email": "ghost@example.com"})
    assert r.status_code == 200 and "dev_reset_link" not in r.json()
