import pytest
from app import create_app, db
from app.models import Requirement, TestCase, TestStep


@pytest.fixture
def client():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test-secret",
        }
    )
    with app.app_context():
        db.create_all()
        req = Requirement(code="R-1", title="User login")
        db.session.add(req)
        db.session.flush()
        tc = TestCase(code="TC-1", title="Valid login", requirement_id=req.id)
        db.session.add(tc)
        db.session.flush()
        s1 = TestStep(
            test_case_id=tc.id, order_index=1, description="Open login", result="untested"
        )
        s2 = TestStep(
            test_case_id=tc.id, order_index=2, description="Submit form", result="untested"
        )
        db.session.add_all([s1, s2])
        db.session.commit()
    with app.test_client() as c:
        yield c


def test_health_endpoints(client):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200


def test_derived_status_rules(client):
    reqs = client.get("/api/requirements").get_json()
    assert reqs[0]["status"] == "Waiting for tests"
    step1_id = reqs[0]["test_cases"][0]["steps"][0]["id"]
    step2_id = reqs[0]["test_cases"][0]["steps"][1]["id"]

    # Fail one step -> Requirement fails
    res = client.patch(
        f"/api/steps/{step1_id}", json={"result": "fail"}, headers={"X-User-Role": "qa"}
    )
    assert res.get_json()["requirement_status"] == "Failed"

    # Pass both steps -> Requirement verified
    client.patch(
        f"/api/steps/{step1_id}", json={"result": "pass"}, headers={"X-User-Role": "qa"}
    )
    res2 = client.patch(
        f"/api/steps/{step2_id}", json={"result": "pass"}, headers={"X-User-Role": "qa"}
    )
    assert res2.get_json()["requirement_status"] == "Verified"


def test_rbac_qa_cannot_delete_requirement(client):
    reqs = client.get("/api/requirements").get_json()
    req_id = reqs[0]["id"]
    res = client.delete(f"/api/requirements/{req_id}", headers={"X-User-Role": "qa"})
    assert res.status_code == 403


def test_soft_delete_and_manager_undo(client):
    reqs = client.get("/api/requirements").get_json()
    req_id = reqs[0]["id"]

    # Manager deletes R-1
    del_res = client.delete(
        f"/api/requirements/{req_id}", headers={"X-User-Role": "manager"}
    )
    assert del_res.status_code == 200
    assert len(client.get("/api/requirements").get_json()) == 0

    # Find deletion history entry
    history = client.get("/api/history").get_json()
    del_entry = next(h for h in history if h["action_type"] == "delete_req")

    # QA cannot undo
    qa_undo = client.post(
        f"/api/history/{del_entry['id']}/undo", headers={"X-User-Role": "qa"}
    )
    assert qa_undo.status_code == 403

    # Manager undoes deletion -> R-1 and its test case come back
    mgr_undo = client.post(
        f"/api/history/{del_entry['id']}/undo", headers={"X-User-Role": "manager"}
    )
    assert mgr_undo.status_code == 200
    restored_reqs = client.get("/api/requirements").get_json()
    assert len(restored_reqs) == 1
    assert len(restored_reqs[0]["test_cases"]) == 1