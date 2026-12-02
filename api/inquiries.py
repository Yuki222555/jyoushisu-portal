from flask import Blueprint, request, jsonify
from db import get_conn

inquiries_bp = Blueprint("inquiries", __name__)

_COLS = {
    "title": "title", "content": "content", "requester": "requester",
    "assignee": "assignee", "status": "status", "priority": "priority", "notes": "notes",
}


def _inq(row):
    d = dict(row)
    return {
        "id": d["id"], "title": d["title"], "content": d["content"],
        "requester": d["requester"], "assignee": d["assignee"],
        "status": d["status"], "priority": d["priority"], "notes": d["notes"],
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
        "resolvedAt": d["resolved_at"] or None,
    }


@inquiries_bp.get("")
def get_inquiries():
    status = request.args.get("status")
    with get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM inquiry WHERE status=? ORDER BY id DESC", (status,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM inquiry ORDER BY id DESC").fetchall()
    return jsonify([_inq(r) for r in rows])


@inquiries_bp.post("")
def add_inquiry():
    data = request.get_json(force=True) or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO inquiry (title, content, requester, assignee, status, priority, notes)"
            " VALUES (?,?,?,?,?,?,?)",
            (title, data.get("content", ""), data.get("requester", ""),
             data.get("assignee", ""), data.get("status", "未対応"),
             data.get("priority", "普通"), data.get("notes", ""))
        )
        row = conn.execute("SELECT * FROM inquiry WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_inq(row)), 201


@inquiries_bp.put("/<int:iid>")
def update_inquiry(iid):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    sets = ", ".join(f"{_COLS[k]}=?" for k in updates)
    new_status = updates.get("status") or data.get("status")
    if new_status == "解決済":
        sets += ", resolved_at=COALESCE(NULLIF(resolved_at,''), datetime('now','localtime'))"
    elif new_status and new_status != "解決済":
        sets += ", resolved_at=''"
    vals = list(updates.values()) + [iid]
    with get_conn() as conn:
        conn.execute(
            f'UPDATE inquiry SET {sets}, updated_at=datetime("now","localtime") WHERE id=?', vals
        )
        row = conn.execute("SELECT * FROM inquiry WHERE id=?", (iid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_inq(row))


@inquiries_bp.delete("/<int:iid>")
def delete_inquiry(iid):
    with get_conn() as conn:
        conn.execute("DELETE FROM inquiry WHERE id=?", (iid,))
    return "", 204
