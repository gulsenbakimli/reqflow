import os
import random
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request, render_template, Response, current_app
from werkzeug.utils import secure_filename
from app import db
from app.models import (
    Project,
    Epic,
    Sprint,
    Requirement,
    TestCase,
    TestStep,
    Evidence,
    HistoryLog,
)

api_bp = Blueprint("api", __name__)


def get_role():
    role = request.headers.get("X-User-Role", "manager").strip().lower()
    if role not in {"manager", "ba", "qa"}:
        return "manager"
    return role


def log_action(action, role, requirement_id=None, action_type="info"):
    entry = HistoryLog(
        action=action,
        actor_role=role,
        requirement_id=requirement_id,
        action_type=action_type,
    )
    db.session.add(entry)


def allowed_file(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def serialize_requirement(req):
    return {
        "id": req.id,
        "code": req.code,
        "title": req.title,
        "description": req.description,
        "priority": req.priority,
        "epic_id": req.epic_id,
        "sprint_id": req.sprint_id,
        "status": req.derived_status,
        "test_cases": [
            {
                "id": tc.id,
                "code": tc.code,
                "title": tc.title,
                "status": tc.derived_status,
                "steps": [
                    {
                        "id": s.id,
                        "order_index": s.order_index,
                        "description": s.description,
                        "result": s.result,
                    }
                    for s in tc.steps
                ],
                "evidences": [
                    {
                        "id": e.id,
                        "filename": e.filename,
                        "content_type": e.content_type,
                        "uploaded_at": e.uploaded_at.isoformat(),
                    }
                    for e in tc.evidences
                ],
            }
            for tc in req.test_cases
        ],
    }


@api_bp.route("/")
def index():
    return render_template("index.html")


# --- Projects & Epics ---
@api_bp.route("/api/projects", methods=["GET"])
def list_projects():
    projects = Project.query.order_by(Project.id.asc()).all()
    return jsonify(
        [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "archived": p.archived,
            }
            for p in projects
        ]
    )


@api_bp.route("/api/projects", methods=["POST"])
def create_project():
    role = get_role()
    if role != "manager":
        return jsonify({"error": "Only Managers can create projects."}), 403
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Project name is required."}), 400
    project = Project(
        name=name,
        description=(data.get("description") or "").strip(),
    )
    db.session.add(project)
    log_action(f"Project '{project.name}' created", role)
    db.session.commit()
    return jsonify(
        {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "archived": project.archived,
        }
    ), 201


@api_bp.route("/api/epics", methods=["GET"])
def list_epics():
    epics = Epic.query.all()
    return jsonify(
        [
            {
                "id": e.id,
                "project_id": e.project_id,
                "title": e.title,
                "priority": e.priority,
                "archived": e.archived,
            }
            for e in epics
        ]
    )


@api_bp.route("/api/epics", methods=["POST"])
def create_epic():
    role = get_role()
    if role != "manager":
        return jsonify({"error": "Only Managers can create epics."}), 403
    data = request.get_json() or {}
    project_id = data.get("project_id")
    project = (
        db.session.get(Project, project_id) if project_id else Project.query.first()
    )
    if not project:
        project = Project(name="Default Project")
        db.session.add(project)
        db.session.flush()
    epic = Epic(
        project_id=project.id,
        title=data.get("title", "New Epic"),
        priority=data.get("priority", "medium"),
    )
    db.session.add(epic)
    log_action(f"Epic '{epic.title}' created under '{project.name}'", role)
    db.session.commit()
    return jsonify(
        {
            "id": epic.id,
            "project_id": epic.project_id,
            "title": epic.title,
            "priority": epic.priority,
            "archived": epic.archived,
        }
    ), 201


@api_bp.route("/api/epics/<int:epic_id>", methods=["PATCH"])
def update_epic(epic_id):
    role = get_role()
    if role != "manager":
        return jsonify({"error": "Only Managers can edit epics."}), 403
    epic = db.session.get(Epic, epic_id)
    if not epic:
        return jsonify({"error": "Epic not found."}), 404
    data = request.get_json() or {}
    if "title" in data and data["title"].strip():
        epic.title = data["title"].strip()
    if "priority" in data:
        epic.priority = data["priority"]
    if "project_id" in data and data["project_id"]:
        epic.project_id = data["project_id"]
    log_action(f"Epic '{epic.title}' updated", role)
    db.session.commit()
    return jsonify(
        {
            "id": epic.id,
            "project_id": epic.project_id,
            "title": epic.title,
            "priority": epic.priority,
            "archived": epic.archived,
        }
    )
    
@api_bp.route("/api/epics/<int:epic_id>/archive", methods=["PATCH"])
def archive_epic(epic_id):
    role = get_role()
    if role != "manager":
        return jsonify({"error": "Only Managers can archive epics."}), 403
    epic = db.session.get(Epic, epic_id)
    if not epic:
        return jsonify({"error": "Epic not found."}), 404
    epic.archived = not epic.archived
    state = "archived" if epic.archived else "unarchived"
    log_action(f"Epic '{epic.title}' {state}", role)
    db.session.commit()
    return jsonify({"id": epic.id, "archived": epic.archived})


# --- Requirements ---
@api_bp.route("/api/requirements", methods=["GET"])
def list_requirements():
    reqs = (
        Requirement.query.filter(Requirement.deleted_at.is_(None))
        .order_by(Requirement.id.asc())
        .all()
    )
    return jsonify([serialize_requirement(r) for r in reqs])


@api_bp.route("/api/requirements", methods=["POST"])
def create_requirement():
    role = get_role()
    if role not in {"manager", "ba"}:
        return jsonify({"error": "Only Managers and BAs can create requirements."}), 403
    data = request.get_json() or {}
    next_num = (db.session.query(db.func.max(Requirement.id)).scalar() or 0) + 1
    req = Requirement(
        code=f"R-{next_num}",
        title=data.get("title", "Untitled Requirement"),
        description=data.get("description", ""),
        acceptance_criteria=data.get("acceptance_criteria", ""),
        priority=data.get("priority", "medium"),
        epic_id=data.get("epic_id"),
        sprint_id=data.get("sprint_id"),
    )
    db.session.add(req)
    db.session.flush()
    log_action(f"Requirement {req.code} created", role, requirement_id=req.id)
    db.session.commit()
    return jsonify(serialize_requirement(req)), 201

@api_bp.route("/api/requirements/<int:req_id>", methods=["PATCH"])
def update_requirement(req_id):
    role = get_role()
    if role not in {"manager", "ba"}:
        return jsonify({"error": "Only Managers and BAs can edit requirements."}), 403
    req = db.session.get(Requirement, req_id)
    if not req or req.deleted_at is not None:
        return jsonify({"error": "Requirement not found."}), 404
    data = request.get_json() or {}
    if "title" in data and data["title"].strip():
        req.title = data["title"].strip()
    if "description" in data:
        req.description = data["description"]
    if "priority" in data:
        req.priority = data["priority"]
    if "epic_id" in data:
        req.epic_id = data["epic_id"]
    if "sprint_id" in data:
        req.sprint_id = data["sprint_id"]
    log_action(f"Requirement {req.code} updated", role, requirement_id=req.id)
    db.session.commit()
    return jsonify(serialize_requirement(req))

@api_bp.route("/api/requirements/<int:req_id>", methods=["DELETE"])
def delete_requirement(req_id):
    role = get_role()
    if role not in {"manager", "ba"}:
        return jsonify({"error": "Only Managers and BAs can delete requirements."}), 403
    req = db.session.get(Requirement, req_id)
    if not req or req.deleted_at is not None:
        return jsonify({"error": "Requirement not found."}), 404
    req.deleted_at = datetime.now(timezone.utc)
    log_action(
        f"Requirement {req.code} deleted",
        role,
        requirement_id=req.id,
        action_type="delete_req",
    )
    db.session.commit()
    return jsonify({"id": req.id, "code": req.code, "deleted": True})


# --- Sprints ---
@api_bp.route("/api/sprints", methods=["GET"])
def list_sprints():
    sprints = Sprint.query.all()
    return jsonify(
        [
            {
                "id": s.id,
                "name": s.name,
                "goal": s.goal,
                "state": s.state,
                "requirements": [
                    serialize_requirement(r)
                    for r in s.requirements
                    if r.deleted_at is None
                ],
            }
            for s in sprints
        ]
    )


@api_bp.route("/api/sprints/<int:sprint_id>/requirements", methods=["POST"])
def add_req_to_sprint(sprint_id):
    role = get_role()
    if role != "manager":
        return jsonify({"error": "Only Managers can manage sprint scope."}), 403
    data = request.get_json() or {}
    req = db.session.get(Requirement, data.get("requirement_id"))
    sprint = db.session.get(Sprint, sprint_id)
    if not req or not sprint:
        return jsonify({"error": "Sprint or requirement not found."}), 404
    req.sprint_id = sprint.id
    log_action(f"Requirement {req.code} added to {sprint.name}", role, req.id)
    db.session.commit()
    return jsonify(serialize_requirement(req))


@api_bp.route(
    "/api/sprints/<int:sprint_id>/requirements/<int:req_id>", methods=["DELETE"]
)
def remove_req_from_sprint(sprint_id, req_id):
    role = get_role()
    if role != "manager":
        return jsonify({"error": "Only Managers can manage sprint scope."}), 403
    req = db.session.get(Requirement, req_id)
    if not req or req.sprint_id != sprint_id:
        return jsonify({"error": "Requirement not in this sprint."}), 404
    req.sprint_id = None
    log_action(f"Requirement {req.code} removed from sprint", role, req.id)
    db.session.commit()
    return jsonify({"id": req.id, "sprint_id": None})


# --- Test Steps (Live Derived Status) ---
@api_bp.route("/api/steps/<int:step_id>", methods=["PATCH"])
def update_step_result(step_id):
    role = get_role()
    if role != "qa":
        return jsonify({"error": "Only QA analysts can update test step results."}), 403
    step = db.session.get(TestStep, step_id)
    if not step:
        return jsonify({"error": "Test step not found."}), 404
    result = (request.get_json() or {}).get("result", "untested").lower()
    if result not in {"untested", "pass", "fail"}:
        return jsonify({"error": "Invalid step result."}), 400
    step.result = result
    req = step.test_case.requirement
    log_action(
        f"{step.test_case.code} step marked {result.upper()} (derived {req.code}: {req.derived_status})",
        role,
        requirement_id=req.id,
    )
    db.session.commit()
    return jsonify(
        {
            "step_id": step.id,
            "result": step.result,
            "test_case_status": step.test_case.derived_status,
            "requirement_status": req.derived_status,
        }
    )


# --- Evidence Upload (Stateless, stored in DB) ---
@api_bp.route("/api/test-cases/<int:tc_id>/evidence", methods=["POST"])
def upload_evidence(tc_id):
    role = get_role()
    if role != "qa":
        return jsonify({"error": "Only QA analysts can upload evidence."}), 403
    tc = db.session.get(TestCase, tc_id)
    if not tc:
        return jsonify({"error": "Test case not found."}), 404
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "No file provided."}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed. Use PNG, JPG, or PDF."}), 400

    filename = secure_filename(file.filename)
    evidence = Evidence(
        test_case_id=tc.id,
        filename=filename,
        content_type=file.mimetype or "application/octet-stream",
        data=file.read(),
        uploaded_by=role,
    )
    db.session.add(evidence)
    log_action(f"Evidence '{filename}' attached to {tc.code}", role, tc.requirement_id)
    db.session.commit()
    return jsonify({"id": evidence.id, "filename": evidence.filename}), 201


@api_bp.route("/api/evidence/<int:ev_id>", methods=["GET"])
def download_evidence(ev_id):
    ev = db.session.get(Evidence, ev_id)
    if not ev:
        return jsonify({"error": "Evidence not found."}), 404
    return Response(
        ev.data,
        mimetype=ev.content_type,
        headers={"Content-Disposition": f'inline; filename="{ev.filename}"'},
    )


# --- History & Undo Soft Delete ---
@api_bp.route("/api/history", methods=["GET"])
def list_history():
    entries = HistoryLog.query.order_by(HistoryLog.created_at.desc()).all()
    return jsonify(
        [
            {
                "id": h.id,
                "action": h.action,
                "actor_role": h.actor_role,
                "requirement_id": h.requirement_id,
                "action_type": h.action_type,
                "restored": h.restored,
                "created_at": h.created_at.isoformat(),
            }
            for h in entries
        ]
    )


@api_bp.route("/api/history/<int:history_id>/undo", methods=["POST"])
def undo_delete(history_id):
    role = get_role()
    if role != "manager":
        return jsonify({"error": "Only Managers can undo deletions."}), 403
    entry = db.session.get(HistoryLog, history_id)
    if not entry or entry.action_type != "delete_req" or entry.restored:
        return jsonify({"error": "This action cannot be undone."}), 400
    req = db.session.get(Requirement, entry.requirement_id)
    if not req:
        return jsonify({"error": "Requirement record not found."}), 404
    req.deleted_at = None
    entry.restored = True
    log_action(
        f"Requirement {req.code} restored",
        role,
        requirement_id=req.id,
        action_type="restore_req",
    )
    db.session.commit()
    return jsonify(serialize_requirement(req))


# --- Optional AI Support (drafts only, user accepts/dismisses) ---
@api_bp.route("/api/ai/sprint-summary", methods=["POST"])
def ai_sprint_summary():
    reqs = Requirement.query.filter(Requirement.deleted_at.is_(None)).all()
    verified = sum(1 for r in reqs if r.derived_status == "Verified")
    failed = sum(1 for r in reqs if r.derived_status == "Failed")
    waiting = sum(1 for r in reqs if r.derived_status == "Waiting for tests")
    draft = (
        f"Currently tracking {len(reqs)} active requirements: "
        f"{verified} verified, {failed} failed, and {waiting} waiting for tests. "
        f"Focus next on resolving failed test steps before closing the sprint."
    )
    return jsonify({"draft": draft, "ai_enabled": current_app.config["AI_ENABLED"]})


@api_bp.route("/api/ai/suggest-test-case", methods=["POST"])
def ai_suggest_test_case():
    data = request.get_json() or {}
    title = (data.get("requirement_title") or "this requirement").strip()
    existing = [t.lower() for t in data.get("existing_titles", [])]

    templates = [
        {
            "title": f"Validate happy path for {title}",
            "steps": [
                f"Open the screen related to '{title}' with valid inputs",
                "Submit the primary action and wait for confirmation",
                "Refresh the page and verify the saved state persists",
            ],
        },
        {
            "title": f"Reject invalid or empty input in {title}",
            "steps": [
                f"Navigate to '{title}' and leave required fields blank or invalid",
                "Attempt to submit the action",
                "Confirm a clear inline validation message appears without crashing",
            ],
        },
        {
            "title": f"Handle timeout and retry for {title}",
            "steps": [
                f"Simulate a slow or interrupted connection during '{title}'",
                "Confirm the UI handles the failure gracefully without duplicate records",
                "Retry the action and verify it succeeds cleanly",
            ],
        },
        {
            "title": f"Verify role permissions for {title}",
            "steps": [
                f"Switch to an unauthorized role and open '{title}'",
                "Confirm restricted controls are disabled or blocked with a 403 warning",
                "Switch back to an authorized role and verify normal access",
            ],
        },
    ]

    unused = [t for t in templates if t["title"].lower() not in existing]
    choice = random.choice(unused if unused else templates)
    return jsonify(choice)