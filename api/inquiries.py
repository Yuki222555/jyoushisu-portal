from flask import Blueprint, request, jsonify
from db import get_conn

inquiries_bp = Blueprint("inquiries", __name__)

_COLS = {
    "title": "title", "content": "content", "requester": "requester",
    "assignee": "assignee", "status": "status", "priority": "priority",
    "notes": "notes", "category": "category", "subcategory": "subcategory",
    "solution": "solution", "faq": "faq",
}


def _inq(row):
    d = dict(row)
    return {
        "id": d["id"], "title": d["title"], "content": d["content"],
        "requester": d["requester"], "assignee": d["assignee"],
        "status": d["status"], "priority": d["priority"], "notes": d["notes"],
        "category": d.get("category", "依頼系"),
        "subcategory": d.get("subcategory", ""),
        "solution": d.get("solution", ""),
        "faq": bool(d.get("faq", 0)),
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
        "resolvedAt": d["resolved_at"] or None,
    }


@inquiries_bp.get("")
def get_inquiries():
    status = request.args.get("status")
    with get_conn() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM inquiries WHERE status=? ORDER BY id DESC", (status,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM inquiries ORDER BY id DESC").fetchall()
    return jsonify([_inq(r) for r in rows])


@inquiries_bp.post("")
def add_inquiry():
    data = request.get_json(force=True) or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO inquiries (title, content, requester, assignee, status, priority,"
            " notes, category, subcategory, solution, faq, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,datetime('now','localtime'),datetime('now','localtime'))",
            (title, data.get("content", ""), data.get("requester", ""),
             data.get("assignee", ""), data.get("status", "未対応"),
             data.get("priority", "普通"), data.get("notes", ""),
             data.get("category", "依頼系"), data.get("subcategory", "その他依頼"),
             data.get("solution", ""), int(data.get("faq", 0)))
        )
        row = conn.execute("SELECT * FROM inquiries WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_inq(row)), 201


@inquiries_bp.put("/<int:iid>")
def update_inquiry(iid):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    if "faq" in updates:
        updates["faq"] = int(updates["faq"])
    sets = ", ".join(f"{_COLS[k]}=?" for k in updates)
    new_status = updates.get("status") or data.get("status")
    if new_status == "解決済":
        sets += ", resolved_at=COALESCE(NULLIF(resolved_at,''), datetime('now','localtime'))"
    elif new_status and new_status != "解決済":
        sets += ", resolved_at=''"
    vals = list(updates.values()) + [iid]
    with get_conn() as conn:
        conn.execute(
            f'UPDATE inquiries SET {sets}, updated_at=datetime("now","localtime") WHERE id=?', vals
        )
        row = conn.execute("SELECT * FROM inquiries WHERE id=?", (iid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_inq(row))


@inquiries_bp.delete("/<int:iid>")
def delete_inquiry(iid):
    with get_conn() as conn:
        conn.execute("DELETE FROM inquiries WHERE id=?", (iid,))
    return "", 204
