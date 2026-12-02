from flask import Blueprint, request, jsonify
from db import get_conn

meetings_bp = Blueprint("meetings", __name__)

_COLS = {
    "title": "title", "date": "date", "attendees": "attendees",
    "content": "content", "decisions": "decisions", "actionItems": "action_items",
}


def _meet(row):
    d = dict(row)
    return {
        "id": d["id"], "title": d["title"], "date": d["date"],
        "attendees": d["attendees"], "content": d["content"],
        "decisions": d["decisions"], "actionItems": d["action_items"],
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
    }


@meetings_bp.get("")
def get_meetings():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM meeting_note ORDER BY date DESC, id DESC").fetchall()
    return jsonify([_meet(r) for r in rows])


@meetings_bp.post("")
def add_meeting():
    data = request.get_json(force=True) or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO meeting_note (title, date, attendees, content, decisions, action_items)"
            " VALUES (?,?,?,?,?,?)",
            (title, data.get("date", ""), data.get("attendees", ""),
             data.get("content", ""), data.get("decisions", ""), data.get("actionItems", ""))
        )
        row = conn.execute("SELECT * FROM meeting_note WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_meet(row)), 201


@meetings_bp.put("/<int:mid>")
def update_meeting(mid):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    sets = ", ".join(f"{_COLS[k]}=?" for k in updates)
    vals = list(updates.values()) + [mid]
    with get_conn() as conn:
        conn.execute(
            f'UPDATE meeting_note SET {sets}, updated_at=datetime("now","localtime") WHERE id=?', vals
        )
        row = conn.execute("SELECT * FROM meeting_note WHERE id=?", (mid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_meet(row))


@meetings_bp.delete("/<int:mid>")
def delete_meeting(mid):
    with get_conn() as conn:
        conn.execute("DELETE FROM meeting_note WHERE id=?", (mid,))
    return "", 204
