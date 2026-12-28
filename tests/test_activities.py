import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def client(monkeypatch):
    activities = {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 12,
            "participants": ["existing@example.com"],
        }
    }
    monkeypatch.setattr(app_module, "activities", activities)
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_list_activities(client):
    # Arrange
    expected_participants = ["existing@example.com"]

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()["Chess Club"]["participants"] == expected_participants


def test_signup_adds_participant(client):
    # Arrange
    email = "new@example.com"

    # Act
    response = client.post("/activities/Chess Club/signup", params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for Chess Club"}
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com", email
    ]


def test_duplicate_signup_is_rejected(client):
    # Arrange
    email = "existing@example.com"

    # Act
    response = client.post("/activities/Chess Club/signup", params={"email": email})

    # Assert
    assert response.status_code == 400
    assert client.get("/activities").json()["Chess Club"]["participants"] == [email]


def test_unregister_removes_only_selected_participant(client):
    # Arrange
    client.post("/activities/Chess Club/signup", params={"email": "other@example.com"})

    # Act
    response = client.delete(
        "/activities/Chess Club/signup", params={"email": "existing@example.com"}
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered existing@example.com from Chess Club"
    }
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "other@example.com"
    ]


def test_unregister_unknown_participant_is_rejected(client):
    # Arrange
    email = "missing@example.com"

    # Act
    response = client.delete("/activities/Chess Club/signup", params={"email": email})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student not signed up for this activity"
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com"
    ]


@pytest.mark.parametrize("method", ["post", "delete"])
def test_unknown_activity_is_rejected(client, method):
    # Arrange
    request = getattr(client, method)

    # Act
    response = request("/activities/Missing/signup", params={"email": "student@example.com"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


@pytest.mark.parametrize("method", ["post", "delete"])
def test_signup_and_unregister_require_email(client, method):
    # Arrange
    request = getattr(client, method)

    # Act
    response = request("/activities/Chess Club/signup")

    # Assert
    assert response.status_code == 422
