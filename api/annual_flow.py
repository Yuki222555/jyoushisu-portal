from flask import Blueprint, request, jsonify
from db import get_conn

annual_flow_bp = Blueprint("annual_flow", __name__)


def _row(r):
    d = dict(r)
    return {
        "id": d["id"],
        "type": d["type"],
        "category": d.get("category", ""),
        "content": d.get("content", ""),
        "detail": d.get("detail", ""),
        "person": d.get("person", ""),
        "freq": d.get("freq", ""),
        "startMonth": d.get("start_month", 0),
        "endMonth": d.get("end_month", 0),
        "status": d.get("status", "未"),
        "color": d.get("color", "#6b7280"),
        "memo": d.get("memo", ""),
        "link": d.get("link", ""),
        "sortOrder": d.get("sort_order", 0),
        "createdAt": d["created_at"],
        "updatedAt": d["updated_at"],
    }


@annual_flow_bp.get("")
def get_items():
    type_filter = request.args.get("type")
    with get_conn() as conn:
        if type_filter:
            rows = conn.execute(
                "SELECT * FROM annual_flow_items WHERE type=? ORDER BY sort_order, id",
                (type_filter,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM annual_flow_items ORDER BY sort_order, id"
            ).fetchall()
    return jsonify([_row(r) for r in rows])


@annual_flow_bp.post("")
def add_item():
    data = request.get_json(force=True) or {}
    content = data.get("content", "").strip()
    if not content:
        return jsonify(error="content is required"), 400
    item_type = data.get("type", "regular")
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO annual_flow_items"
            " (type, category, content, detail, person, freq,"
            "  start_month, end_month, status, color, memo, link, sort_order,"
            "  created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,datetime('now','localtime'),datetime('now','localtime'))",
            (item_type, data.get("category", ""), content,
             data.get("detail", ""), data.get("person", ""),
             data.get("freq", ""),
             int(data.get("startMonth", 0)), int(data.get("endMonth", 0)),
             data.get("status", "未"), data.get("color", "#6b7280"),
             data.get("memo", ""), data.get("link", ""),
             int(data.get("sortOrder", 0)))
        )
        row = conn.execute("SELECT * FROM annual_flow_items WHERE id=?",
                           (cur.lastrowid,)).fetchone()
    return jsonify(_row(row)), 201


@annual_flow_bp.put("/<int:item_id>")
def update_item(item_id):
    data = request.get_json(force=True) or {}
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM annual_flow_items WHERE id=?", (item_id,)
        ).fetchone()
        if not existing:
            return jsonify(error="not found"), 404
        e = dict(existing)
        conn.execute(
            "UPDATE annual_flow_items SET"
            " type=?, category=?, content=?, detail=?, person=?, freq=?,"
            " start_month=?, end_month=?, status=?, color=?, memo=?, link=?,"
            " sort_order=?, updated_at=datetime('now','localtime')"
            " WHERE id=?",
            (data.get("type", e["type"]),
             data.get("category", e["category"]),
             data.get("content", e["content"]) or e["content"],
             data.get("detail", e["detail"]),
             data.get("person", e["person"]),
             data.get("freq", e["freq"]),
             int(data.get("startMonth", e["start_month"])),
             int(data.get("endMonth", e["end_month"])),
             data.get("status", e["status"]),
             data.get("color", e["color"]),
             data.get("memo", e["memo"]),
             data.get("link", e["link"]),
             int(data.get("sortOrder", e["sort_order"])),
             item_id)
        )
        row = conn.execute("SELECT * FROM annual_flow_items WHERE id=?",
                           (item_id,)).fetchone()
    return jsonify(_row(row))


@annual_flow_bp.delete("/<int:item_id>")
def delete_item(item_id):
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT 1 FROM annual_flow_items WHERE id=?", (item_id,)
        ).fetchone()
        if not existing:
            return jsonify(error="not found"), 404
        conn.execute("DELETE FROM annual_flow_items WHERE id=?", (item_id,))
    return jsonify(ok=True)
