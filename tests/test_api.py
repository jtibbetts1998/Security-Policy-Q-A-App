from pathlib import Path

from fastapi.testclient import TestClient

from app.config import DATABASE_PATH
from app.main import app


def setup_module() -> None:
    Path(DATABASE_PATH).unlink(missing_ok=True)


def teardown_module() -> None:
    Path(DATABASE_PATH).unlink(missing_ok=True)


def test_core_read_endpoints() -> None:
    with TestClient(app) as client:
        for path in (
            "/",
            "/health",
            "/api/config",
            "/api/dashboard",
            "/api/documents",
            "/api/assessments",
            "/api/poams",
        ):
            response = client.get(path)
            assert response.status_code == 200


def test_poam_lifecycle() -> None:
    with TestClient(app) as client:
        created = client.post(
            "/api/poams",
            json={
                "title": "Test remediation",
                "control_ref": "AC",
                "severity": "medium",
                "owner": "Tester",
                "due_date": "2026-07-30",
                "status": "open",
                "description": "Test item",
            },
        )
        assert created.status_code == 200
        poam_id = created.json()["id"]

        updated = client.patch(f"/api/poams/{poam_id}", json={"status": "closed"})
        assert updated.status_code == 200
        assert updated.json()["status"] == "closed"

        deleted = client.delete(f"/api/poams/{poam_id}")
        assert deleted.status_code == 200


def test_assessment_update() -> None:
    with TestClient(app) as client:
        assessment_id = client.get("/api/assessments").json()["assessments"][0]["id"]
        updated = client.patch(
            f"/api/assessments/{assessment_id}",
            json={"status": "partial", "evidence_count": 2},
        )
        assert updated.status_code == 200
        assert updated.json()["status"] == "partial"
        assert updated.json()["evidence_count"] == 2
