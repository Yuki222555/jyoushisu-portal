from datetime import datetime
from extensions import db


class BoardPerson(db.Model):
    __tablename__ = "board_persons"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tasks = db.relationship("BoardTask", backref="person_ref", lazy=True,
                            foreign_keys="BoardTask.person_id", cascade="all, delete-orphan")
    plans = db.relationship("BoardPlan", backref="person_ref", lazy=True,
                            foreign_keys="BoardPlan.person_id", cascade="all, delete-orphan")


class BoardTask(db.Model):
    __tablename__ = "board_tasks"
    id = db.Column(db.Integer, primary_key=True)
    person_id = db.Column(db.Integer, db.ForeignKey("board_persons.id"), nullable=False)
    name = db.Column(db.String(500), nullable=False)
    percent = db.Column(db.Integer, default=0)
    status = db.Column(db.String(50), default="未着手")
    from_person = db.Column(db.String(100))
    note = db.Column(db.Text)
    due_date = db.Column(db.String(10))   # YYYY-MM-DD
    priority = db.Column(db.String(20), default="なし")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


class BoardPlan(db.Model):
    __tablename__ = "board_plans"
    id = db.Column(db.Integer, primary_key=True)
    person_id = db.Column(db.Integer, db.ForeignKey("board_persons.id"), nullable=False)
    date = db.Column(db.String(10), nullable=False)   # YYYY-MM-DD
    task_name = db.Column(db.String(500), nullable=False)
    hours = db.Column(db.Float, default=0)
    done = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Device(db.Model):
    __tablename__ = "devices"
    id = db.Column(db.Integer, primary_key=True)
    asset_no = db.Column(db.String(50))
    device_type = db.Column(db.String(50), default="PC")
    maker = db.Column(db.String(100))
    model = db.Column(db.String(200))
    serial = db.Column(db.String(100))
    os = db.Column(db.String(100))
    cpu = db.Column(db.String(100))
    ram = db.Column(db.String(50))
    storage = db.Column(db.String(50))
    assigned_user = db.Column(db.String(100))
    location = db.Column(db.String(200))
    status = db.Column(db.String(50), default="使用中")
    purchased_at = db.Column(db.String(10))    # YYYY-MM-DD
    warranty_until = db.Column(db.String(10))  # YYYY-MM-DD
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    checklists = db.relationship("SetupChecklist", backref="device", lazy=True,
                                 cascade="all, delete-orphan")


class SetupChecklist(db.Model):
    __tablename__ = "setup_checklists"
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey("devices.id"), nullable=False)
    item = db.Column(db.String(500), nullable=False)
    done = db.Column(db.Boolean, default=False)
    done_by = db.Column(db.String(100))
    done_at = db.Column(db.DateTime)
    sort_order = db.Column(db.Integer, default=0)


class Smartphone(db.Model):
    __tablename__ = "smartphones"
    id = db.Column(db.Integer, primary_key=True)
    asset_no = db.Column(db.String(50))
    maker = db.Column(db.String(100))
    model = db.Column(db.String(200))
    assigned_user = db.Column(db.String(100))
    phone_number = db.Column(db.String(50))
    carrier = db.Column(db.String(50))
    sim_no = db.Column(db.String(100))
    status = db.Column(db.String(50), default="未着手")
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


class Inquiry(db.Model):
    __tablename__ = "inquiries"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False)
    content = db.Column(db.Text)
    requester = db.Column(db.String(100))
    assignee = db.Column(db.String(100))
    status = db.Column(db.String(50), default="未対応")
    priority = db.Column(db.String(20), default="普通")
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)


class MeetingNote(db.Model):
    __tablename__ = "meeting_notes"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False)
    date = db.Column(db.String(10))          # YYYY-MM-DD
    attendees = db.Column(db.Text)           # カンマ区切り
    content = db.Column(db.Text)
    decisions = db.Column(db.Text)
    action_items = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
