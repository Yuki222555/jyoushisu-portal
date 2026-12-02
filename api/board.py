from datetime import datetime
from flask import Blueprint, request, jsonify, abort
from extensions import db
from models.models import BoardPerson, BoardTask, BoardPlan

board_bp = Blueprint("board", __name__)


# ── 担当者 ────────────────────────────────────────────────────────────────

@board_bp.route("/persons", methods=["GET"])
def get_persons():
    persons = BoardPerson.query.order_by(BoardPerson.sort_order, BoardPerson.id).all()
    return jsonify([{"id": p.id, "name": p.name} for p in persons])


@board_bp.route("/persons", methods=["POST"])
def add_person():
    data = request.json or {}
    name = (data.get("name") or "").strip()
    if not name:
        abort(400, "name is required")
    if BoardPerson.query.filter_by(name=name).first():
        abort(409, "already exists")
    p = BoardPerson(name=name)
    db.session.add(p)
    db.session.commit()
    return jsonify({"id": p.id, "name": p.name}), 201


@board_bp.route("/persons/<int:pid>", methods=["PUT"])
def update_person(pid):
    p = BoardPerson.query.get_or_404(pid)
    data = request.json or {}
    new_name = (data.get("name") or "").strip()
    if not new_name:
        abort(400, "name is required")
    if new_name != p.name and BoardPerson.query.filter_by(name=new_name).first():
        abort(409, "already exists")
    p.name = new_name
    db.session.commit()
    return jsonify({"id": p.id, "name": p.name})


@board_bp.route("/persons/<int:pid>", methods=["DELETE"])
def delete_person(pid):
    p = BoardPerson.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    return "", 204


# ── タスク ────────────────────────────────────────────────────────────────

def task_dict(t):
    return {
        "id": t.id,
        "personId": t.person_id,
        "personName": t.person_ref.name,
        "name": t.name,
        "percent": t.percent,
        "status": t.status,
        "fromPerson": t.from_person,
        "note": t.note,
        "dueDate": t.due_date,
        "priority": t.priority,
        "createdAt": t.created_at.isoformat(),
        "updatedAt": t.updated_at.isoformat(),
    }


@board_bp.route("/tasks", methods=["GET"])
def get_tasks():
    q = BoardTask.query
    pid = request.args.get("personId")
    if pid:
        q = q.filter_by(person_id=int(pid))
    tasks = q.order_by(BoardTask.created_at).all()
    return jsonify([task_dict(t) for t in tasks])


@board_bp.route("/tasks", methods=["POST"])
def add_task():
    data = request.json or {}
    person_id = data.get("personId")
    if not person_id:
        abort(400, "personId is required")
    BoardPerson.query.get_or_404(person_id)
    t = BoardTask(
        person_id=person_id,
        name=data.get("name", ""),
        percent=data.get("percent", 0),
        status=data.get("status", "未着手"),
        from_person=data.get("fromPerson"),
        note=data.get("note"),
        due_date=data.get("dueDate"),
        priority=data.get("priority", "なし"),
    )
    db.session.add(t)
    db.session.commit()
    return jsonify(task_dict(t)), 201


@board_bp.route("/tasks/<int:tid>", methods=["PUT"])
def update_task(tid):
    t = BoardTask.query.get_or_404(tid)
    data = request.json or {}
    for js_key, col in [("name","name"),("percent","percent"),("status","status"),
                         ("fromPerson","from_person"),("note","note"),
                         ("dueDate","due_date"),("priority","priority")]:
        if js_key in data:
            setattr(t, col, data[js_key])
    t.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(task_dict(t))


@board_bp.route("/tasks/<int:tid>", methods=["DELETE"])
def delete_task(tid):
    t = BoardTask.query.get_or_404(tid)
    db.session.delete(t)
    db.session.commit()
    return "", 204


# ── スケジュール（日次予定） ───────────────────────────────────────────────

def plan_dict(p):
    return {
        "id": p.id,
        "personId": p.person_id,
        "date": p.date,
        "taskName": p.task_name,
        "hours": p.hours,
        "done": p.done,
        "sortOrder": p.sort_order,
    }


@board_bp.route("/plans", methods=["GET"])
def get_plans():
    q = BoardPlan.query
    pid = request.args.get("personId")
    date = request.args.get("date")
    if pid:
        q = q.filter_by(person_id=int(pid))
    if date:
        q = q.filter_by(date=date)
    plans = q.order_by(BoardPlan.date, BoardPlan.sort_order).all()
    return jsonify([plan_dict(p) for p in plans])


@board_bp.route("/plans", methods=["POST"])
def add_plan():
    data = request.json or {}
    p = BoardPlan(
        person_id=data["personId"],
        date=data["date"],
        task_name=data.get("taskName", ""),
        hours=data.get("hours", 0),
        done=data.get("done", False),
        sort_order=data.get("sortOrder", 0),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(plan_dict(p)), 201


@board_bp.route("/plans/<int:pid>", methods=["PUT"])
def update_plan(pid):
    p = BoardPlan.query.get_or_404(pid)
    data = request.json or {}
    for js_key, col in [("taskName","task_name"),("hours","hours"),
                         ("done","done"),("sortOrder","sort_order")]:
        if js_key in data:
            setattr(p, col, data[js_key])
    db.session.commit()
    return jsonify(plan_dict(p))


@board_bp.route("/plans/<int:pid>", methods=["DELETE"])
def delete_plan(pid):
    p = BoardPlan.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    return "", 204
