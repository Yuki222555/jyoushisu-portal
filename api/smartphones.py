from flask import Blueprint, request, jsonify
from db import get_conn

smartphones_bp = Blueprint("smartphones", __name__)

_COLS = {
    "assetNo": "asset_no", "maker": "maker", "model": "model",
    "assignedUser": "assigned_user", "phoneNumber": "phone_number",
    "carrier": "carrier", "simNo": "sim_no", "status": "status", "notes": "notes",
}


def _phone(row):
    d = dict(row)
    return {
        "id": d["id"], "assetNo": d["asset_no"], "maker": d["maker"],
        "model": d["model"], "assignedUser": d["assigned_user"],
        "phoneNumber": d["phone_number"], "carrier": d["carrier"],
        "simNo": d["sim_no"], "status": d["status"], "notes": d["notes"],
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
    }


@smartphones_bp.get("")
def get_smartphones():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM smartphone ORDER BY asset_no, id").fetchall()
    return jsonify([_phone(r) for r in rows])


@smartphones_bp.post("")
def add_smartphone():
    data = request.get_json(force=True) or {}
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO smartphone (asset_no, maker, model, assigned_user, phone_number,"
            " carrier, sim_no, status, notes) VALUES (?,?,?,?,?,?,?,?,?)",
            (data.get("assetNo", ""), data.get("maker", ""), data.get("model", ""),
             data.get("assignedUser", ""), data.get("phoneNumber", ""),
             data.get("carrier", ""), data.get("simNo", ""),
             data.get("status", "使用中"), data.get("notes", ""))
        )
        row = conn.execute("SELECT * FROM smartphone WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_phone(row)), 201


@smartphones_bp.put("/<int:sid>")
def update_smartphone(sid):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    sets = ", ".join(f"{_COLS[k]}=?" for k in updates)
    vals = list(updates.values()) + [sid]
    with get_conn() as conn:
        conn.execute(
            f'UPDATE smartphone SET {sets}, updated_at=datetime("now","localtime") WHERE id=?', vals
        )
        row = conn.execute("SELECT * FROM smartphone WHERE id=?", (sid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_phone(row))


@smartphones_bp.delete("/<int:sid>")
def delete_smartphone(sid):
    with get_conn() as conn:
        conn.execute("DELETE FROM smartphone WHERE id=?", (sid,))
    return "", 204
