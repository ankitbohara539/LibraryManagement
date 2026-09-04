from app.domain.models import User, UserStatus
from app.infrastructure.database import SessionLocal

from conftest import login


def test_register_login_refresh_logout(client):
    registered = client.post(
        "/api/v1/auth/register",
        json={"name": "New Reader", "email": "new@example.com", "password": "reader-password"},
    )
    assert registered.status_code == 201
    tokens = login(client, "new@example.com", "reader-password")
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert reused.status_code == 401
    logout = client.post("/api/v1/auth/logout", json={"refresh_token": refreshed.json()["refresh_token"]})
    assert logout.status_code == 204


def test_admin_routes_reject_user_and_accept_admin(client):
    user_tokens = login(client)
    denied = client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {user_tokens['access_token']}"})
    assert denied.status_code == 403
    admin_tokens = login(client, "admin@example.com", "admin-password")
    allowed = client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {admin_tokens['access_token']}"})
    assert allowed.status_code == 200
    assert allowed.json()["books"] == 3


def test_suspended_user_cannot_access_protected_routes(client):
    tokens = login(client)
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "reader@example.com").one()
        user.status = UserStatus.SUSPENDED
        db.commit()
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert response.status_code == 403
    denied_login = client.post("/api/v1/auth/login", json={"email": "reader@example.com", "password": "reader-password"})
    assert denied_login.status_code == 403
    denied_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert denied_refresh.status_code == 403
