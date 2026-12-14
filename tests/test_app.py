import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def activity_data(monkeypatch):
    activities = {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 12,
            "participants": ["existing@mergington.edu"],
        }
    }
    monkeypatch.setattr(app_module, "activities", activities)
    return activities


@pytest.fixture
def client(activity_data):
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_root_redirects_to_index(client):
    # Arrange
    expected_location = "/static/index.html"

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == expected_location


def test_get_activities(client, activity_data):
    # Arrange
    expected_activities = activity_data

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == expected_activities


def test_signup_adds_participant(client, activity_data):
    # Arrange
    email = "new@mergington.edu"

    # Act
    response = client.post("/activities/Chess Club/signup", params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for Chess Club"}
    assert activity_data["Chess Club"]["participants"] == [
        "existing@mergington.edu",
        email,
    ]


def test_signup_rejects_existing_participant(client, activity_data):
    # Arrange
    email = "existing@mergington.edu"

    # Act
    response = client.post("/activities/Chess Club/signup", params={"email": email})

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Student already signed up for this activity"}
    assert activity_data["Chess Club"]["participants"] == [email]


def test_unregister_removes_participant(client, activity_data):
    # Arrange
    email = "existing@mergington.edu"

    # Act
    response = client.delete(
        "/activities/Chess Club/unregister", params={"email": email}
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from Chess Club"}
    assert activity_data["Chess Club"]["participants"] == []


def test_unregister_rejects_absent_participant(client, activity_data):
    # Arrange
    email = "absent@mergington.edu"

    # Act
    response = client.delete(
        "/activities/Chess Club/unregister", params={"email": email}
    )

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Student is not signed up for this activity"}
    assert activity_data["Chess Club"]["participants"] == ["existing@mergington.edu"]


@pytest.mark.parametrize(
    ("method", "action"), [("POST", "signup"), ("DELETE", "unregister")]
)
def test_unknown_activity_returns_not_found(client, activity_data, method, action):
    # Arrange
    email = "student@mergington.edu"

    # Act
    response = client.request(
        method, f"/activities/Unknown Club/{action}", params={"email": email}
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
    assert activity_data["Chess Club"]["participants"] == ["existing@mergington.edu"]


@pytest.mark.parametrize(
    ("method", "action"), [("POST", "signup"), ("DELETE", "unregister")]
)
def test_missing_email_returns_validation_error(client, activity_data, method, action):
    # Arrange
    url = f"/activities/Chess Club/{action}"

    # Act
    response = client.request(method, url)

    # Assert
    assert response.status_code == 422
    assert activity_data["Chess Club"]["participants"] == ["existing@mergington.edu"]
