from flask import Blueprint, request, jsonify
from db import get_conn

projects_bp = Blueprint("projects", __name__)

TASK_COLS = {"title", "description", "assignee", "status", "due_date", "priority", "sort_order", "tags"}


def _task(row):
    d = dict(row)
    return {
        "id": d["id"], "projectId": d["project_id"],
        "title": d["title"], "description": d["description"],
        "assignee": d["assignee"], "status": d["status"],
        "dueDate": d["due_date"], "priority": d["priority"],
        "sortOrder": d["sort_order"],
        "tags": d.get("tags", ""),
        "commentCount": d.get("comment_count", 0),
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
    }


# ── プロジェクト ───────────────────────────────────────────
@projects_bp.get("")
def get_projects():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
        result = []
        for r in rows:
            d = dict(r)
            counts = conn.execute(
                "SELECT status, COUNT(*) as cnt FROM project_tasks WHERE project_id=? GROUP BY status",
                (d["id"],)
            ).fetchall()
            d["taskCounts"] = {c["status"]: c["cnt"] for c in counts}
            d["taskTotal"] = sum(c["cnt"] for c in counts)
            result.append(d)
    return jsonify(result)


@projects_bp.post("")
def add_project():
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify(error="name required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO projects (name, description, color) VALUES (?,?,?)",
            (name, data.get("description", ""), data.get("color", "#1878c8"))
        )
        row = conn.execute("SELECT * FROM projects WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


@projects_bp.put("/<int:pid>")
def update_project(pid):
    data = request.get_json(force=True) or {}
    fields = {k: v for k, v in data.items() if k in ("name", "description", "color", "status")}
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE projects SET {sets}, updated_at=datetime('now','localtime') WHERE id=?",
            list(fields.values()) + [pid]
        )
        row = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(dict(row))


@projects_bp.delete("/<int:pid>")
def delete_project(pid):
    with get_conn() as conn:
        conn.execute("DELETE FROM projects WHERE id=?", (pid,))
    return "", 204


# ── タスク ─────────────────────────────────────────────────
@projects_bp.get("/<int:pid>/tasks")
def get_tasks(pid):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT t.*, (SELECT COUNT(*) FROM project_task_comments WHERE task_id=t.id) as comment_count "
            "FROM project_tasks t WHERE project_id=? ORDER BY sort_order, id",
            (pid,)
        ).fetchall()
    return jsonify([_task(r) for r in rows])


@projects_bp.post("/<int:pid>/tasks")
def add_task(pid):
    data = request.get_json(force=True) or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify(error="title required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO project_tasks (project_id, title, description, assignee, status, due_date, priority)"
            " VALUES (?,?,?,?,?,?,?)",
            (pid, title, data.get("description", ""), data.get("assignee", ""),
             data.get("status", "やること"), data.get("due_date", ""), data.get("priority", "中"))
        )
        row = conn.execute(
            "SELECT t.*, (SELECT COUNT(*) FROM project_task_comments WHERE task_id=t.id) as comment_count "
            "FROM project_tasks t WHERE t.id=?", (cur.lastrowid,)
        ).fetchone()
    return jsonify(_task(row)), 201


@projects_bp.put("/<int:pid>/tasks/<int:tid>")
def update_task(pid, tid):
    data = request.get_json(force=True) or {}
    fields = {k: v for k, v in data.items() if k in TASK_COLS}
    if not fields:
        return jsonify(error="no fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE project_tasks SET {sets}, updated_at=datetime('now','localtime') WHERE id=? AND project_id=?",
            list(fields.values()) + [tid, pid]
        )
        row = conn.execute(
            "SELECT t.*, (SELECT COUNT(*) FROM project_task_comments WHERE task_id=t.id) as comment_count "
            "FROM project_tasks t WHERE t.id=?", (tid,)
        ).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_task(row))


@projects_bp.delete("/<int:pid>/tasks/<int:tid>")
def delete_task(pid, tid):
    with get_conn() as conn:
        conn.execute("DELETE FROM project_tasks WHERE id=? AND project_id=?", (tid, pid))
    return "", 204


# ── コメント ───────────────────────────────────────────────
@projects_bp.get("/<int:pid>/tasks/<int:tid>/comments")
def get_comments(pid, tid):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM project_task_comments WHERE task_id=? ORDER BY id", (tid,)
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@projects_bp.post("/<int:pid>/tasks/<int:tid>/comments")
def add_comment(pid, tid):
    data = request.get_json(force=True) or {}
    content = data.get("content", "").strip()
    if not content:
        return jsonify(error="content required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO project_task_comments (task_id, content, author) VALUES (?,?,?)",
            (tid, content, data.get("author", ""))
        )
        row = conn.execute(
            "SELECT * FROM project_task_comments WHERE id=?", (cur.lastrowid,)
        ).fetchone()
    return jsonify(dict(row)), 201


@projects_bp.delete("/<int:pid>/tasks/<int:tid>/comments/<int:cid>")
def delete_comment(pid, tid, cid):
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM project_task_comments WHERE id=? AND task_id=?", (cid, tid)
        )
    return "", 204
