from flask import Blueprint, request, jsonify
from db import get_conn

licenses_bp = Blueprint("licenses", __name__)


@licenses_bp.get("")
def get_all():
    with get_conn() as conn:
        sw = conn.execute(
            "SELECT * FROM license_software ORDER BY sort_order, id"
        ).fetchall()
        asgns = conn.execute(
            "SELECT la.*, ls.name as software_name, ls.color as software_color "
            "FROM license_assignments la "
            "JOIN license_software ls ON la.software_id = ls.id "
            "ORDER BY la.employee_name, ls.sort_order, ls.id"
        ).fetchall()
    return jsonify({
        "software": [dict(s) for s in sw],
        "assignments": [dict(a) for a in asgns],
    })


@licenses_bp.post("/software")
def add_software():
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify(error="name required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO license_software (name, total_count, color, renewal_date, notes, sort_order) "
            "VALUES (?, ?, ?, ?, ?, (SELECT COALESCE(MAX(sort_order),0)+10 FROM license_software))",
            (name, int(data.get("totalCount", 0)), data.get("color", "#6b7280"),
             data.get("renewalDate", ""), data.get("notes", ""))
        )
        row = conn.execute("SELECT * FROM license_software WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


@licenses_bp.put("/software/<int:sw_id>")
def update_software(sw_id):
    data = request.get_json(force=True) or {}
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM license_software WHERE id=?", (sw_id,)).fetchone()
        if not existing:
            return jsonify(error="not found"), 404
        e = dict(existing)
        conn.execute(
            "UPDATE license_software SET name=?, total_count=?, color=?, renewal_date=?, notes=?, "
            "updated_at=datetime('now','localtime') WHERE id=?",
            (data.get("name", e["name"]),
             int(data.get("totalCount", e["total_count"])),
             data.get("color", e["color"]),
             data.get("renewalDate", e["renewal_date"]),
             data.get("notes", e["notes"]),
             sw_id)
        )
        row = conn.execute("SELECT * FROM license_software WHERE id=?", (sw_id,)).fetchone()
    return jsonify(dict(row))


@licenses_bp.delete("/software/<int:sw_id>")
def delete_software(sw_id):
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM license_software WHERE id=?", (sw_id,)).fetchone():
            return jsonify(error="not found"), 404
        conn.execute("DELETE FROM license_assignments WHERE software_id=?", (sw_id,))
        conn.execute("DELETE FROM license_software WHERE id=?", (sw_id,))
    return jsonify(ok=True)


@licenses_bp.post("/assignments")
def add_assignment():
    data = request.get_json(force=True) or {}
    sw_id = data.get("softwareId")
    name = data.get("employeeName", "").strip()
    if not sw_id or not name:
        return jsonify(error="softwareId and employeeName required"), 400
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM license_software WHERE id=?", (sw_id,)).fetchone():
            return jsonify(error="software not found"), 404
        if conn.execute(
            "SELECT 1 FROM license_assignments WHERE software_id=? AND employee_name=?",
            (sw_id, name)
        ).fetchone():
            return jsonify(error="already assigned"), 409
        cur = conn.execute(
            "INSERT INTO license_assignments (software_id, employee_name, email, department, "
            "employee_code, kanri_no, pc_name, assigned_date, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (sw_id, name, data.get("email", ""), data.get("department", ""),
             data.get("employeeCode", ""), data.get("kanriNo", ""), data.get("pcName", ""),
             data.get("assignedDate", ""), data.get("notes", ""))
        )
        row = conn.execute(
            "SELECT la.*, ls.name as software_name, ls.color as software_color "
            "FROM license_assignments la JOIN license_software ls ON la.software_id=ls.id "
            "WHERE la.id=?", (cur.lastrowid,)
        ).fetchone()
    return jsonify(dict(row)), 201


@licenses_bp.put("/assignments/employee")
def update_employee():
    data = request.get_json(force=True) or {}
    old_name = data.get("oldName", "").strip()
    new_name = data.get("newName", "").strip()
    if not old_name or not new_name:
        return jsonify(error="oldName and newName required"), 400
    with get_conn() as conn:
        if not conn.execute(
            "SELECT 1 FROM license_assignments WHERE employee_name=?", (old_name,)
        ).fetchone():
            return jsonify(error="employee not found"), 404
        conn.execute(
            "UPDATE license_assignments SET employee_name=?, department=?, employee_code=?, "
            "kanri_no=?, pc_name=?, updated_at=datetime('now','localtime') WHERE employee_name=?",
            (new_name, data.get("department", ""),
             data.get("employeeCode", ""), data.get("kanriNo", ""), data.get("pcName", ""), old_name)
        )
    return jsonify(ok=True)


@licenses_bp.delete("/assignments/<int:asgn_id>")
def delete_assignment(asgn_id):
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM license_assignments WHERE id=?", (asgn_id,)).fetchone():
            return jsonify(error="not found"), 404
        conn.execute("DELETE FROM license_assignments WHERE id=?", (asgn_id,))
    return jsonify(ok=True)
