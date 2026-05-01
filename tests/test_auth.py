from fastapi.testclient import TestClient
from main import app
import random

client = TestClient(app)


def test_register_user():
    num = random.randint(100000, 999999)
    response = client.post("/users/register", json={
        "first_name": "Test",
        "last_name": "User",
        "email": f"test{num}@ironledger.com",
        "phone": "3051234567",
        "ssn_last_four": "1234",
        "date_of_birth": "2000-01-15",
        "balance": 50000.00,
        "password": "testpassword123"
    })
    assert response.status_code == 200
    assert "ssn_last_four" not in response.json()


def test_login_success():
    num = random.randint(100000, 999999)
    email = f"login{num}@ironledger.com"
    client.post("/users/register", json={
        "first_name": "Login",
        "last_name": "Test",
        "email": email,
        "ssn_last_four": "1234",
        "date_of_birth": "2000-01-15",
        "password": "mypassword123"
    })
    response = client.post("/users/login", data={
        "username": email,
        "password": "mypassword123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password():
    num = random.randint(100000, 999999)
    email = f"wrongpass{num}@ironledger.com"
    client.post("/users/register", json={
        "first_name": "Wrong",
        "last_name": "Pass",
        "email": email,
        "ssn_last_four": "1234",
        "date_of_birth": "2000-01-15",
        "password": "correctpassword"
    })
    response = client.post("/users/login", data={
        "username": email,
        "password": "wrongpassword"
    })
    assert response.status_code == 401


def test_protected_route_without_token():
    response = client.get("/users/me")
    assert response.status_code == 401


def test_protected_route_with_token():
    num = random.randint(100000, 999999)
    email = f"protected{num}@ironledger.com"
    client.post("/users/register", json={
        "first_name": "Protected",
        "last_name": "Test",
        "email": email,
        "ssn_last_four": "1234",
        "date_of_birth": "2000-01-15",
        "password": "mypassword123"
    })
    login_response = client.post("/users/login", data={
        "username": email,
        "password": "mypassword123"
    })
    token = login_response.json()["access_token"]
    response = client.get("/users/me", headers={
        "Authorization": f"Bearer {token}"
    })
    assert response.status_code == 200
    assert response.json()["email"] == email