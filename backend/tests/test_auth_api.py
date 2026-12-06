"""Integration tests for Authentication, Password Reset, and History endpoints."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.models import User

# In-memory test SQLite DB
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_auth.db"
test_engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

Base.metadata.drop_all(bind=test_engine)
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_user_registration_and_duplicate():
    email = "testuser1@example.com"
    payload = {
        "full_name": "Test User",
        "email": email,
        "password": "StrongPassword123!"
    }
    # 1. Register new user
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["user"]["email"] == email

    # 2. Duplicate registration should fail
    res_dup = client.post("/api/auth/register", json=payload)
    assert res_dup.status_code == 400
    assert "already exists" in res_dup.json()["detail"]


def test_user_login_and_invalid_credentials():
    email = "login_test@example.com"
    pw = "SecretPass123!"
    # Register
    client.post("/api/auth/register", json={"full_name": "Login Tester", "email": email, "password": pw})

    # Successful login
    res_ok = client.post("/api/auth/login", json={"email": email, "password": pw})
    assert res_ok.status_code == 200
    assert "access_token" in res_ok.json()

    # Wrong password
    res_fail = client.post("/api/auth/login", json={"email": email, "password": "WrongPassword"})
    assert res_fail.status_code == 401


def test_protected_route_and_me():
    email = "protected_test@example.com"
    pw = "SecretPass123!"
    reg = client.post("/api/auth/register", json={"full_name": "Protected Tester", "email": email, "password": pw})
    token = reg.json()["access_token"]

    # Without token
    res_no_auth = client.get("/api/auth/me")
    assert res_no_auth.status_code == 401

    # With valid Bearer token
    res_auth = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res_auth.status_code == 200
    assert res_auth.json()["email"] == email


def test_forgot_and_reset_password_flow():
    email = "reset_test@example.com"
    pw = "OldPassword123!"
    client.post("/api/auth/register", json={"full_name": "Reset Tester", "email": email, "password": pw})

    # Forgot password request
    res_forgot = client.post("/api/auth/forgot-password", json={"email": email})
    assert res_forgot.status_code == 200
    dev_token = res_forgot.json().get("dev_reset_token")
    assert dev_token is not None

    # Reset password with token
    new_pw = "NewAwesomePassword123!"
    res_reset = client.post("/api/auth/reset-password", json={"token": dev_token, "new_password": new_pw})
    assert res_reset.status_code == 200

    # Single-use: reusing the token must fail
    res_reuse = client.post("/api/auth/reset-password", json={"token": dev_token, "new_password": "AnotherPassword1!"})
    assert res_reuse.status_code == 400

    # Login with new password works
    res_login_new = client.post("/api/auth/login", json={"email": email, "password": new_pw})
    assert res_login_new.status_code == 200


def test_user_history_isolation():
    # User A
    user_a = client.post("/api/auth/register", json={"full_name": "User A", "email": "userA@example.com", "password": "Password123!"}).json()
    token_a = user_a["access_token"]

    # User B
    user_b = client.post("/api/auth/register", json={"full_name": "User B", "email": "userB@example.com", "password": "Password123!"}).json()
    token_b = user_b["access_token"]

    # User A saves comparison
    sim_res = client.post(
        "/api/tools/similarity-check",
        json={"doc1": "Document Alpha", "doc2": "Document Beta", "save_to_history": True},
        headers={"Authorization": f"Bearer {token_a}"}
    )
    assert sim_res.status_code == 200
    record_id = sim_res.json().get("record_id")
    assert record_id is not None

    # User A sees 1 record
    hist_a = client.get("/api/history", headers={"Authorization": f"Bearer {token_a}"}).json()
    assert len(hist_a) >= 1
    assert any(r["id"] == record_id for r in hist_a)

    # User B cannot see User A's record in list or detail
    hist_b = client.get("/api/history", headers={"Authorization": f"Bearer {token_b}"}).json()
    assert not any(r["id"] == record_id for r in hist_b)

    detail_b = client.get(f"/api/history/{record_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert detail_b.status_code == 404
