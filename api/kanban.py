from flask import Blueprint, request, jsonify
from db import get_conn

kanban_bp = Blueprint("kanban", __name__)


def _col(row):
    d = dict(row)
    return {"id": d["id"], "name": d["name"], "color": d["color"], "sortOrder": d["sort_order"]}


def _task(row):
    d = dict(row)
    return {
        "id": d["id"], "columnId": d["column_id"], "title": d["title"],
        "description": d["description"], "assignee": d["assignee"],
        "dueDate": d["due_date"], "labelText": d["label_text"],
        "labelColor": d["label_color"], "coverColor": d["cover_color"],
        "archived": bool(d["archived"]), "sortOrder": d["sort_order"],
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
    }


# ── カラム ─────────────────────────────────────────────────
@kanban_bp.get("/columns")
def get_columns():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM kb_columns ORDER BY sort_order, id").fetchall()
    return jsonify([_col(r) for r in rows])


@kanban_bp.post("/columns")
def add_column():
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify(error="name required"), 400
    with get_conn() as conn:
        max_order = conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM kb_columns").fetchone()[0]
        cur = conn.execute(
            "INSERT INTO kb_columns (name, color, sort_order) VALUES (?,?,?)",
            (name, data.get("color", "#6b7280"), max_order + 10)
        )
        row = conn.execute("SELECT * FROM kb_columns WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_col(row)), 201


@kanban_bp.put("/columns/<int:cid>")
def update_column(cid):
    data = request.get_json(force=True) or {}
    fields = {k: v for k, v in data.items() if k in ("name", "color", "sort_order")}
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE kb_columns SET {sets} WHERE id=?", list(fields.values()) + [cid])
        row = conn.execute("SELECT * FROM kb_columns WHERE id=?", (cid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_col(row))


@kanban_bp.delete("/columns/<int:cid>")
def delete_column(cid):
    with get_conn() as conn:
        conn.execute("UPDATE kb_tasks SET column_id=NULL WHERE column_id=?", (cid,))
        conn.execute("DELETE FROM kb_columns WHERE id=?", (cid,))
    return "", 204


# ── タスク ─────────────────────────────────────────────────
@kanban_bp.get("/tasks")
def get_tasks():
    archived = request.args.get("archived", "0")
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM kb_tasks WHERE archived=? ORDER BY sort_order, id",
            (1 if archived == "1" else 0,)
        ).fetchall()
    return jsonify([_task(r) for r in rows])


@kanban_bp.post("/tasks")
def add_task():
    data = request.get_json(force=True) or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify(error="title required"), 400
    col_id = data.get("columnId")
    with get_conn() as conn:
        max_order = conn.execute(
            "SELECT COALESCE(MAX(sort_order),0) FROM kb_tasks WHERE column_id IS ?", (col_id,)
        ).fetchone()[0]
        cur = conn.execute(
            "INSERT INTO kb_tasks (column_id, title, description, assignee, due_date, "
            "label_text, label_color, cover_color, sort_order) VALUES (?,?,?,?,?,?,?,?,?)",
            (col_id, title, data.get("description", ""), data.get("assignee", ""),
             data.get("dueDate", ""), data.get("labelText", ""), data.get("labelColor", ""),
             data.get("coverColor", ""), max_order + 10)
        )
        row = conn.execute("SELECT * FROM kb_tasks WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_task(row)), 201


TASK_COLS = {"column_id", "title", "description", "assignee", "due_date",
             "label_text", "label_color", "cover_color", "archived", "sort_order"}

_KEY_MAP = {
    "columnId": "column_id", "dueDate": "due_date",
    "labelText": "label_text", "labelColor": "label_color",
    "coverColor": "cover_color", "sortOrder": "sort_order",
}


@kanban_bp.put("/tasks/<int:tid>")
def update_task(tid):
    data = request.get_json(force=True) or {}
    fields = {}
    for k, v in data.items():
        col = _KEY_MAP.get(k, k)
        if col in TASK_COLS:
            fields[col] = v
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE kb_tasks SET {sets}, updated_at=datetime('now','localtime') WHERE id=?",
            list(fields.values()) + [tid]
        )
        row = conn.execute("SELECT * FROM kb_tasks WHERE id=?", (tid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_task(row))


@kanban_bp.delete("/tasks/<int:tid>")
def delete_task(tid):
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_tasks WHERE id=?", (tid,))
    return "", 204


# ── コメント ───────────────────────────────────────────────
@kanban_bp.get("/tasks/<int:tid>/comments")
def get_comments(tid):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM kb_comments WHERE task_id=? ORDER BY id", (tid,)
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@kanban_bp.post("/tasks/<int:tid>/comments")
def add_comment(tid):
    data = request.get_json(force=True) or {}
    content = data.get("content", "").strip()
    if not content:
        return jsonify(error="content required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO kb_comments (task_id, author, content) VALUES (?,?,?)",
            (tid, data.get("author", ""), content)
        )
        row = conn.execute("SELECT * FROM kb_comments WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


@kanban_bp.delete("/tasks/<int:tid>/comments/<int:cid>")
def delete_comment(tid, cid):
    with get_conn() as conn:
        conn.execute("DELETE FROM kb_comments WHERE id=? AND task_id=?", (cid, tid))
    return "", 204
