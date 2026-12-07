from flask import Blueprint, request, jsonify
from db import get_conn

setup_config_bp = Blueprint("setup_config", __name__)


def _row(r):
    d = dict(r)
    return {
        "id": d["id"],
        "category": d["category"],
        "itemName": d["item_name"],
        "value": d["value"],
        "notes": d["notes"],
        "sortOrder": d["sort_order"],
        "updatedAt": d["updated_at"],
    }


@setup_config_bp.get("")
def get_all():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM setup_config ORDER BY sort_order, id"
        ).fetchall()
    return jsonify([_row(r) for r in rows])


@setup_config_bp.post("")
def add_item():
    data = request.get_json(force=True) or {}
    item_name = (data.get("itemName") or "").strip()
    if not item_name:
        return jsonify(error="itemName is required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO setup_config (category, item_name, value, notes, sort_order)"
            " VALUES (?,?,?,?,?)",
            (
                (data.get("category") or "一般").strip(),
                item_name,
                (data.get("value") or "").strip(),
                (data.get("notes") or "").strip(),
                int(data.get("sortOrder") or 0),
            ),
        )
        row = conn.execute("SELECT * FROM setup_config WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_row(row)), 201


@setup_config_bp.put("/<int:cid>")
def update_item(cid):
    data = request.get_json(force=True) or {}
    allowed = {"category": "category", "itemName": "item_name",
                "value": "value", "notes": "notes", "sortOrder": "sort_order"}
    updates = {allowed[k]: v for k, v in data.items() if k in allowed}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    sets = ", ".join(f"{col}=?" for col in updates)
    vals = list(updates.values()) + [cid]
    with get_conn() as conn:
        conn.execute(
            f"UPDATE setup_config SET {sets}, updated_at=datetime('now','localtime') WHERE id=?",
            vals,
        )
        row = conn.execute("SELECT * FROM setup_config WHERE id=?", (cid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_row(row))


@setup_config_bp.delete("/<int:cid>")
def delete_item(cid):
    with get_conn() as conn:
        conn.execute("DELETE FROM setup_config WHERE id=?", (cid,))
    return "", 204
