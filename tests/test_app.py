import os
import pytest

os.environ.setdefault("SECRET_KEY", "testing-only-secret-key")

from app import app, limiter
from database import init_db, get_db_connection
from werkzeug.security import check_password_hash


@pytest.fixture
def client(tmp_path):
    test_database = tmp_path / "test.db"

    app.config.update(
        TESTING=True,
        DATABASE=test_database,
        WTF_CSRF_ENABLED=False,
        RATELIMIT_ENABLED=False
    )

    limiter.enabled = False
    init_db(test_database)

    with app.test_client() as client:
        yield client


def register(client, username="testuser"):
    return client.post(
        "/register",
        data={
            "username": username,
            "password": "SecurePassword123!"
        },
        follow_redirects=True
    )


def login(client, username="testuser"):
    return client.post(
        "/login",
        data={
            "username": username,
            "password": "SecurePassword123!"
        },
        follow_redirects=True
    )


def add_vehicle(client):
    return client.post(
        "/vehicles/add",
        data={
            "make": "BMW",
            "model": "M340i",
            "year": "2022",
            "mileage": "43000"
        },
        follow_redirects=True
    )


# Authentication tests

def test_registration(client):
    response = register(client)
    assert b"Account created" in response.data


def test_duplicate_registration(client):
    register(client)
    response = register(client)
    assert b"Unable to register" in response.data


def test_weak_password_rejected(client):
    response = client.post(
        "/register",
        data={
            "username": "weakuser",
            "password": "123"
        }
    )
    assert b"Password must be" in response.data


def test_password_is_hashed(client):
    register(client)

    db = get_db_connection(app.config["DATABASE"])
    user = db.execute(
        "SELECT * FROM users WHERE username = ?",
        ("testuser",)
    ).fetchone()
    db.close()

    assert user["password_hash"] != "SecurePassword123!"
    assert check_password_hash(
        user["password_hash"],
        "SecurePassword123!"
    )


def test_valid_login(client):
    register(client)
    response = login(client)
    assert b"Vehicle Dashboard" in response.data


def test_invalid_login(client):
    register(client)

    response = client.post(
        "/login",
        data={
            "username": "testuser",
            "password": "WrongPassword"
        }
    )

    assert b"Invalid username or password" in response.data


def test_unauthenticated_access(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.location


def test_logout(client):
    register(client)
    login(client)

    client.post("/logout")

    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.location


# Vehicle management tests

def test_add_vehicle(client):
    register(client)
    login(client)

    response = add_vehicle(client)
    assert b"M340i" in response.data
    assert b"Vehicle added successfully" in response.data


def test_invalid_vehicle_mileage(client):
    register(client)
    login(client)

    response = client.post(
        "/vehicles/add",
        data={
            "make": "BMW",
            "model": "M340i",
            "year": "2022",
            "mileage": "-100"
        }
    )

    assert b"Please enter valid" in response.data


def test_edit_vehicle(client):
    register(client)
    login(client)
    add_vehicle(client)

    response = client.post(
        "/vehicles/1/edit",
        data={
            "make": "BMW",
            "model": "M340i",
            "year": "2022",
            "mileage": "45000"
        },
        follow_redirects=True
    )

    assert b"45,000" in response.data


def test_delete_vehicle(client):
    register(client)
    login(client)
    add_vehicle(client)

    response = client.post(
        "/vehicles/1/delete",
        follow_redirects=True
    )

    assert b"Vehicle deleted successfully" in response.data
    assert b"No vehicles added yet" in response.data


# Service record tests

def test_add_service_record(client):
    register(client)
    login(client)
    add_vehicle(client)

    response = client.post(
        "/vehicles/1/services/add",
        data={
            "service_type": "Oil Change",
            "service_date": "2026-01-01",
            "mileage": "42000",
            "cost": "89.99",
            "notes": "Synthetic oil"
        },
        follow_redirects=True
    )

    assert b"Oil Change" in response.data
    assert b"89.99" in response.data


def test_negative_service_cost(client):
    register(client)
    login(client)
    add_vehicle(client)

    response = client.post(
        "/vehicles/1/services/add",
        data={
            "service_type": "Oil Change",
            "service_date": "2026-01-01",
            "mileage": "42000",
            "cost": "-50",
            "notes": ""
        }
    )

    assert b"Please enter valid service information" in response.data


# Security tests

def test_sql_injection_login(client):
    register(client)

    response = client.post(
        "/login",
        data={
            "username": "' OR 1=1 --",
            "password": "anything"
        }
    )

    assert b"Invalid username or password" in response.data

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_vehicle_access_control(client):
    register(client, "owner")
    login(client, "owner")
    add_vehicle(client)
    client.post("/logout")

    register(client, "otheruser")
    login(client, "otheruser")

    response = client.get(
        "/vehicles/1/edit",
        follow_redirects=True
    )

    assert b"access denied" in response.data
    assert b"M340i" not in response.data


def test_service_access_control(client):
    register(client, "owner")
    login(client, "owner")
    add_vehicle(client)
    client.post("/logout")

    register(client, "otheruser")
    login(client, "otheruser")

    response = client.get(
        "/vehicles/1/services",
        follow_redirects=True
    )

    assert b"access denied" in response.data


def test_unauthorized_vehicle_deletion(client):
    register(client, "owner")
    login(client, "owner")
    add_vehicle(client)
    client.post("/logout")

    register(client, "otheruser")
    login(client, "otheruser")

    response = client.post(
        "/vehicles/1/delete",
        follow_redirects=True
    )

    assert b"access denied" in response.data

    db = get_db_connection(app.config["DATABASE"])
    vehicle = db.execute(
        "SELECT * FROM vehicles WHERE id = 1"
    ).fetchone()
    db.close()

    assert vehicle is not None


def test_csrf_protection(client):
    app.config["WTF_CSRF_ENABLED"] = True

    try:
        response = client.post(
            "/login",
            data={
                "username": "testuser",
                "password": "SecurePassword123!"
            }
        )

        assert response.status_code == 400

    finally:
        app.config["WTF_CSRF_ENABLED"] = False
