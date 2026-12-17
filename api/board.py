from datetime import datetime
from flask import Blueprint, request, jsonify
from db import get_conn

board_bp = Blueprint("board", __name__)

_TASK_JOIN = (
    "SELECT bt.*, bp.name AS person_name "
    "FROM board_tasks bt JOIN board_persons bp ON bt.person_id=bp.id"
)
_PLAN_JOIN = (
    "SELECT bp2.*, bp.name AS person_name "
    "FROM board_plans bp2 JOIN board_persons bp ON bp2.person_id=bp.id"
)
_TASK_COLS = {
    "name": "name", "percent": "percent", "status": "status",
    "fromPerson": "from_person", "note": "note", "dueDate": "due_date",
    "priority": "priority", "personId": "person_id",
}
_PLAN_COLS = {
    "taskName": "task_name", "hours": "hours", "done": "done",
    "sortOrder": "sort_order", "date": "date",
    "actualHours": "actual_hours", "category": "category",
    "startTime": "start_time",
}


def _task(row):
    d = dict(row)
    return {
        "id": d["id"], "personId": d["person_id"],
        "personName": d.get("person_name", ""),
        "name": d["name"], "percent": d["percent"], "status": d["status"],
        "fromPerson": d["from_person"], "note": d["note"],
        "dueDate": d["due_date"], "priority": d["priority"],
    }


def _plan(row):
    d = dict(row)
    return {
        "id": d["id"], "personId": d["person_id"],
        "personName": d.get("person_name", ""),
        "date": d["date"], "taskName": d["task_name"],
        "hours": d["hours"], "done": bool(d["done"]), "sortOrder": d["sort_order"],
        "actualHours": d.get("actual_hours"),
        "category": d.get("category", ""),
        "startTime": d.get("start_time", ""),
    }


def _tmpl(row):
    d = dict(row)
    return {
        "id": d["id"], "personId": d["person_id"],
        "taskName": d["task_name"], "hours": d["hours"],
        "category": d.get("category", ""), "startTime": d.get("start_time", ""),
        "repeatType": d["repeat_type"], "dayOfWeek": d["day_of_week"],
    }


# ── 担当者 ──────────────────────────────────────────────────────────────────

@board_bp.get("/persons")
def get_persons():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM board_persons ORDER BY sort_order, id").fetchall()
    return jsonify([{"id": r["id"], "name": r["name"], "sortOrder": r["sort_order"]} for r in rows])


@board_bp.post("/persons")
def add_person():
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify(error="name is required"), 400
    try:
        with get_conn() as conn:
            cur = conn.execute("INSERT INTO board_persons (name) VALUES (?)", (name,))
            row = conn.execute("SELECT * FROM board_persons WHERE id=?", (cur.lastrowid,)).fetchone()
        return jsonify({"id": row["id"], "name": row["name"], "sortOrder": row["sort_order"]}), 201
    except Exception as e:
        if "UNIQUE" in str(e):
            return jsonify(error="already exists"), 409
        raise


@board_bp.put("/persons/<int:pid>")
def update_person(pid):
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    sort_order = data.get("sortOrder")
    if not name and sort_order is None:
        return jsonify(error="name or sortOrder is required"), 400
    with get_conn() as conn:
        if name:
            conn.execute("UPDATE board_persons SET name=? WHERE id=?", (name, pid))
        if sort_order is not None:
            conn.execute("UPDATE board_persons SET sort_order=? WHERE id=?", (sort_order, pid))
        row = conn.execute("SELECT * FROM board_persons WHERE id=?", (pid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify({"id": row["id"], "name": row["name"], "sortOrder": row["sort_order"]})


@board_bp.delete("/persons/<int:pid>")
def delete_person(pid):
    with get_conn() as conn:
        conn.execute("DELETE FROM board_persons WHERE id=?", (pid,))
    return "", 204


# ── タスク ──────────────────────────────────────────────────────────────────

@board_bp.get("/tasks")
def get_tasks():
    pid = request.args.get("personId", type=int)
    with get_conn() as conn:
        if pid:
            rows = conn.execute(_TASK_JOIN + " WHERE bt.person_id=?", (pid,)).fetchall()
        else:
            rows = conn.execute(_TASK_JOIN).fetchall()
    return jsonify([_task(r) for r in rows])


@board_bp.post("/tasks")
def add_task():
    data = request.get_json(force=True) or {}
    pid = data.get("personId")
    name = data.get("name", "").strip()
    if not pid or not name:
        return jsonify(error="personId and name are required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO board_tasks (person_id, name, percent, status, from_person, note, due_date, priority)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (pid, name, data.get("percent", 0), data.get("status", "未着手"),
             data.get("fromPerson", ""), data.get("note", ""),
             data.get("dueDate", ""), data.get("priority", "なし"))
        )
        row = conn.execute(_TASK_JOIN + " WHERE bt.id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_task(row)), 201


@board_bp.put("/tasks/<int:tid>")
def update_task(tid):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _TASK_COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    sets = ", ".join(f"{_TASK_COLS[k]}=?" for k in updates)
    vals = list(updates.values()) + [tid]
    with get_conn() as conn:
        conn.execute(
            f'UPDATE board_tasks SET {sets}, updated_at=datetime("now","localtime") WHERE id=?', vals
        )
        row = conn.execute(_TASK_JOIN + " WHERE bt.id=?", (tid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_task(row))


@board_bp.delete("/tasks/<int:tid>")
def delete_task(tid):
    with get_conn() as conn:
        conn.execute("DELETE FROM board_tasks WHERE id=?", (tid,))
    return "", 204


# ── スケジュール（日次予定） ───────────────────────────────────────────────

@board_bp.get("/plans")
def get_plans():
    pid = request.args.get("personId", type=int)
    date = request.args.get("date")
    q, params, conds = _PLAN_JOIN, [], []
    if pid:
        conds.append("bp2.person_id=?"); params.append(pid)
    if date:
        conds.append("bp2.date=?"); params.append(date)
    if conds:
        q += " WHERE " + " AND ".join(conds)
    q += " ORDER BY bp2.sort_order, bp2.id"
    with get_conn() as conn:
        rows = conn.execute(q, params).fetchall()
    return jsonify([_plan(r) for r in rows])


@board_bp.post("/plans")
def add_plan():
    data = request.get_json(force=True) or {}
    pid = data.get("personId")
    task_name = data.get("taskName", "").strip()
    if not pid or not task_name:
        return jsonify(error="personId and taskName are required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO board_plans (person_id, date, task_name, hours, actual_hours, done, sort_order, category, start_time)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (pid, data.get("date", ""), task_name,
             data.get("hours", 1.0), data.get("actualHours"),
             int(data.get("done", False)), data.get("sortOrder", 0),
             data.get("category", ""), data.get("startTime", ""))
        )
        row = conn.execute(_PLAN_JOIN + " WHERE bp2.id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_plan(row)), 201


@board_bp.put("/plans/<int:plan_id>")
def update_plan(plan_id):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _PLAN_COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    if "done" in updates:
        updates["done"] = int(updates["done"])
    sets = ", ".join(f"{_PLAN_COLS[k]}=?" for k in updates)
    vals = list(updates.values()) + [plan_id]
    with get_conn() as conn:
        conn.execute(f"UPDATE board_plans SET {sets} WHERE id=?", vals)
        row = conn.execute(_PLAN_JOIN + " WHERE bp2.id=?", (plan_id,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_plan(row))


@board_bp.delete("/plans/<int:plan_id>")
def delete_plan(plan_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM board_plans WHERE id=?", (plan_id,))
    return "", 204


# ── カテゴリ ─────────────────────────────────────────────────────────────────

def _cat(row):
    d = dict(row)
    return {"id": d["id"], "name": d["name"], "color": d["color"], "sortOrder": d["sort_order"]}


@board_bp.get("/categories")
def get_categories():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM board_categories ORDER BY sort_order, id").fetchall()
    return jsonify([_cat(r) for r in rows])


@board_bp.post("/categories")
def add_category():
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify(error="name is required"), 400
    color = data.get("color", "#6b7280")
    with get_conn() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO board_categories (name, color, sort_order) VALUES (?,?,?)",
                (name, color,
                 (conn.execute("SELECT COALESCE(MAX(sort_order),0)+10 FROM board_categories").fetchone()[0]))
            )
            row = conn.execute("SELECT * FROM board_categories WHERE id=?", (cur.lastrowid,)).fetchone()
        except Exception as e:
            if "UNIQUE" in str(e):
                return jsonify(error="already exists"), 409
            raise
    return jsonify(_cat(row)), 201


@board_bp.put("/categories/<int:cid>")
def update_category(cid):
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    color = data.get("color")
    sort_order = data.get("sortOrder")
    if not name and color is None and sort_order is None:
        return jsonify(error="no updatable fields"), 400
    with get_conn() as conn:
        if name:
            conn.execute("UPDATE board_categories SET name=? WHERE id=?", (name, cid))
        if color is not None:
            conn.execute("UPDATE board_categories SET color=? WHERE id=?", (color, cid))
        if sort_order is not None:
            conn.execute("UPDATE board_categories SET sort_order=? WHERE id=?", (sort_order, cid))
        row = conn.execute("SELECT * FROM board_categories WHERE id=?", (cid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_cat(row))


@board_bp.delete("/categories/<int:cid>")
def delete_category(cid):
    with get_conn() as conn:
        conn.execute("DELETE FROM board_categories WHERE id=?", (cid,))
    return "", 204


# ── 繰り返しテンプレート ───────────────────────────────────────────────────────

@board_bp.get("/templates")
def get_templates():
    pid = request.args.get("personId", type=int)
    with get_conn() as conn:
        if pid:
            rows = conn.execute(
                "SELECT * FROM board_plan_templates WHERE person_id=? ORDER BY id", (pid,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM board_plan_templates ORDER BY id"
            ).fetchall()
    return jsonify([_tmpl(r) for r in rows])


@board_bp.post("/templates")
def add_template():
    data = request.get_json(force=True) or {}
    pid = data.get("personId")
    task_name = data.get("taskName", "").strip()
    if not pid or not task_name:
        return jsonify(error="personId and taskName are required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO board_plan_templates (person_id, task_name, hours, category, start_time, repeat_type, day_of_week)"
            " VALUES (?,?,?,?,?,?,?)",
            (pid, task_name, data.get("hours", 1.0), data.get("category", ""),
             data.get("startTime", ""), data.get("repeatType", "daily"),
             data.get("dayOfWeek", -1))
        )
        row = conn.execute(
            "SELECT * FROM board_plan_templates WHERE id=?", (cur.lastrowid,)
        ).fetchone()
    return jsonify(_tmpl(row)), 201


@board_bp.delete("/templates/<int:tid>")
def delete_template(tid):
    with get_conn() as conn:
        conn.execute("DELETE FROM board_plan_templates WHERE id=?", (tid,))
    return "", 204


@board_bp.post("/apply-templates")
def apply_templates():
    data = request.get_json(force=True) or {}
    person_id = data.get("personId")
    date_str = data.get("date")
    if not person_id or not date_str:
        return jsonify(error="personId and date required"), 400
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return jsonify(error="invalid date format"), 400
    dow = dt.weekday()  # 0=Mon … 6=Sun
    new_plans = []
    with get_conn() as conn:
        templates = conn.execute(
            "SELECT * FROM board_plan_templates WHERE person_id=?", (person_id,)
        ).fetchall()
        for t in templates:
            if t["repeat_type"] == "daily":
                should = True
            elif t["repeat_type"] == "weekly":
                should = (t["day_of_week"] == dow)
            else:
                should = False
            if not should:
                continue
            existing = conn.execute(
                "SELECT id FROM board_plans WHERE person_id=? AND date=? AND template_id=?",
                (person_id, date_str, t["id"])
            ).fetchone()
            if existing:
                continue
            cur = conn.execute(
                "INSERT INTO board_plans (person_id, date, task_name, hours, done, sort_order, category, start_time, template_id)"
                " VALUES (?,?,?,?,0,0,?,?,?)",
                (person_id, date_str, t["task_name"], t["hours"],
                 t["category"], t["start_time"], t["id"])
            )
            row = conn.execute(_PLAN_JOIN + " WHERE bp2.id=?", (cur.lastrowid,)).fetchone()
            new_plans.append(_plan(row))
    return jsonify(new_plans)
