from flask import Blueprint, request, jsonify, session
from db import get_conn
import json

manuals_bp = Blueprint("manuals", __name__)


@manuals_bp.get("/<page_key>")
def get_manual(page_key):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT data_json FROM manual_pages WHERE page_key=?",
            (page_key,)
        ).fetchone()
    if not row:
        return jsonify(None)
    try:
        return jsonify(json.loads(row["data_json"]))
    except Exception:
        return jsonify(None)


@manuals_bp.put("/<page_key>")
def update_manual(page_key):
    uid = session.get("user_id")
    if not uid:
        return jsonify(error="unauthorized"), 401
    with get_conn() as conn:
        user = conn.execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()
        if not user or user["role"] != "admin":
            return jsonify(error="forbidden"), 403
        data = request.get_json(force=True)
        if data is None:
            return jsonify(error="no data"), 400
        data_str = json.dumps(data, ensure_ascii=False)
        existing = conn.execute(
            "SELECT id FROM manual_pages WHERE page_key=?", (page_key,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE manual_pages SET data_json=?, updated_at=datetime('now','localtime') WHERE page_key=?",
                (data_str, page_key)
            )
        else:
            conn.execute(
                "INSERT INTO manual_pages (page_key, data_json) VALUES (?,?)",
                (page_key, data_str)
            )
    return jsonify({"ok": True})
