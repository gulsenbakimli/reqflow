from datetime import datetime, timezone
from app import db


def utcnow():
    return datetime.now(timezone.utc)


class Project(db.Model):
    __tablename__ = "projects"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    archived = db.Column(db.Boolean, default=False)
    epics = db.relationship("Epic", backref="project", lazy=True)


class Epic(db.Model):
    __tablename__ = "epics"
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    priority = db.Column(db.String(20), default="medium")  # high, medium, low
    archived = db.Column(db.Boolean, default=False)
    requirements = db.relationship("Requirement", backref="epic", lazy=True)


class Sprint(db.Model):
    __tablename__ = "sprints"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    goal = db.Column(db.Text, default="")
    state = db.Column(db.String(20), default="active")  # planned, active, closed
    requirements = db.relationship("Requirement", backref="sprint", lazy=True)


class Requirement(db.Model):
    __tablename__ = "requirements"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)  # e.g., R-1
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    acceptance_criteria = db.Column(db.Text, default="")
    priority = db.Column(db.String(20), default="medium")
    epic_id = db.Column(db.Integer, db.ForeignKey("epics.id"), nullable=True)
    sprint_id = db.Column(db.Integer, db.ForeignKey("sprints.id"), nullable=True)

    # Soft-delete timestamp so Managers can Undo deletions from History
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    test_cases = db.relationship(
        "TestCase", backref="requirement", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def derived_status(self):
        if not self.test_cases:
            return "Waiting for tests"
        statuses = [tc.derived_status for tc in self.test_cases]
        if any(s == "Failed" for s in statuses):
            return "Failed"
        if all(s == "Verified" for s in statuses):
            return "Verified"
        return "Waiting for tests"


class TestCase(db.Model):
    __test__= False
    __tablename__ = "test_cases"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)  # e.g., TC-1
    title = db.Column(db.String(200), nullable=False)
    requirement_id = db.Column(
        db.Integer, db.ForeignKey("requirements.id"), nullable=False
    )
    steps = db.relationship(
        "TestStep",
        backref="test_case",
        lazy=True,
        order_by="TestStep.order_index",
        cascade="all, delete-orphan",
    )
    evidences = db.relationship(
        "Evidence", backref="test_case", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def derived_status(self):
        if not self.steps:
            return "Waiting for tests"
        results = [s.result for s in self.steps]
        if any(r == "fail" for r in results):
            return "Failed"
        if all(r == "pass" for r in results):
            return "Verified"
        return "Waiting for tests"


class TestStep(db.Model):
    __test__= False
    __tablename__ = "test_steps"
    id = db.Column(db.Integer, primary_key=True)
    test_case_id = db.Column(
        db.Integer, db.ForeignKey("test_cases.id"), nullable=False
    )
    order_index = db.Column(db.Integer, nullable=False, default=1)
    description = db.Column(db.String(300), nullable=False)
    result = db.Column(db.String(20), default="untested")  # untested, pass, fail


class Evidence(db.Model):
    __tablename__ = "evidences"
    id = db.Column(db.Integer, primary_key=True)
    test_case_id = db.Column(
        db.Integer, db.ForeignKey("test_cases.id"), nullable=False
    )
    filename = db.Column(db.String(255), nullable=False)
    content_type = db.Column(db.String(100), nullable=False)
    data = db.Column(db.LargeBinary, nullable=False)  # stored in DB to stay stateless
    uploaded_by = db.Column(db.String(20), default="qa")
    uploaded_at = db.Column(db.DateTime(timezone=True), default=utcnow)


class HistoryLog(db.Model):
    __tablename__ = "history_logs"
    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(300), nullable=False)
    actor_role = db.Column(db.String(20), nullable=False)  # manager, ba, qa
    requirement_id = db.Column(db.Integer, nullable=True)  # used for Undo delete
    action_type = db.Column(db.String(40), default="info")  # info, delete_req, restore_req
    restored = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)