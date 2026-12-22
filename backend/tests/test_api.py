from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)

def test_health():
    assert c.get("/health").json() == {"status": "ok"}

def test_requires_login():
    assert c.get("/leads/").status_code == 401

def test_role_gate():
    assert c.get("/leads/", headers={"X-Dev-Role": "strategy"}).status_code == 403
    assert c.get("/leads/", headers={"X-Dev-Role": "officer"}).status_code == 200

def test_me_lists_dashboards():
    r = c.get("/auth/me", headers={"X-Dev-Role": "rm"}).json()
    assert r["dashboards"] == ["crosssell", "value"]
