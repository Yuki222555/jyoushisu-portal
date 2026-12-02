from flask import Blueprint, request, jsonify
from db import get_conn

devices_bp = Blueprint("devices", __name__)

_DEV_COLS = {
    "assetNo": "asset_no", "deviceType": "device_type", "maker": "maker",
    "model": "model", "serial": "serial", "os": "os", "cpu": "cpu",
    "ram": "ram", "storage": "storage", "assignedUser": "assigned_user",
    "location": "location", "status": "status",
    "purchasedAt": "purchased_at", "warrantyUntil": "warranty_until", "notes": "notes",
}
_CHK_COLS = {
    "item": "item", "done": "done", "doneBy": "done_by",
    "doneAt": "done_at", "sortOrder": "sort_order",
}


def _dev(row):
    d = dict(row)
    return {
        "id": d["id"], "assetNo": d["asset_no"], "deviceType": d["device_type"],
        "maker": d["maker"], "model": d["model"], "serial": d["serial"],
        "os": d["os"], "cpu": d["cpu"], "ram": d["ram"], "storage": d["storage"],
        "assignedUser": d["assigned_user"], "location": d["location"],
        "status": d["status"], "purchasedAt": d["purchased_at"],
        "warrantyUntil": d["warranty_until"], "notes": d["notes"],
        "createdAt": d["created_at"], "updatedAt": d["updated_at"],
    }


def _chk(row):
    d = dict(row)
    return {
        "id": d["id"], "deviceId": d["device_id"], "item": d["item"],
        "done": bool(d["done"]), "doneBy": d["done_by"],
        "doneAt": d["done_at"], "sortOrder": d["sort_order"],
    }


@devices_bp.get("")
def get_devices():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM devices ORDER BY asset_no, id").fetchall()
    return jsonify([_dev(r) for r in rows])


@devices_bp.get("/<int:did>")
def get_device(did):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM devices WHERE id=?", (did,)).fetchone()
        checks = conn.execute(
            "SELECT * FROM setup_checklists WHERE device_id=? ORDER BY sort_order, id", (did,)
        ).fetchall()
    if not row:
        return jsonify(error="not found"), 404
    result = _dev(row)
    result["checklist"] = [_chk(c) for c in checks]
    return jsonify(result)


@devices_bp.post("")
def add_device():
    data = request.get_json(force=True) or {}
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO devices (asset_no, device_type, maker, model, serial, os, cpu, ram, storage,"
            " assigned_user, location, status, purchased_at, warranty_until, notes) VALUES"
            " (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (data.get("assetNo", ""), data.get("deviceType", "PC"), data.get("maker", ""),
             data.get("model", ""), data.get("serial", ""), data.get("os", ""),
             data.get("cpu", ""), data.get("ram", ""), data.get("storage", ""),
             data.get("assignedUser", ""), data.get("location", ""),
             data.get("status", "使用中"), data.get("purchasedAt", ""),
             data.get("warrantyUntil", ""), data.get("notes", ""))
        )
        row = conn.execute("SELECT * FROM devices WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_dev(row)), 201


@devices_bp.put("/<int:did>")
def update_device(did):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _DEV_COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    sets = ", ".join(f"{_DEV_COLS[k]}=?" for k in updates)
    vals = list(updates.values()) + [did]
    with get_conn() as conn:
        conn.execute(
            f'UPDATE devices SET {sets}, updated_at=datetime("now","localtime") WHERE id=?', vals
        )
        row = conn.execute("SELECT * FROM devices WHERE id=?", (did,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_dev(row))


@devices_bp.delete("/<int:did>")
def delete_device(did):
    with get_conn() as conn:
        conn.execute("DELETE FROM devices WHERE id=?", (did,))
    return "", 204


# ── セットアップチェックリスト ──────────────────────────────────────────────

@devices_bp.post("/<int:did>/checklist")
def add_check(did):
    data = request.get_json(force=True) or {}
    item = data.get("item", "").strip()
    if not item:
        return jsonify(error="item is required"), 400
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO setup_checklists (device_id, item, done, done_by, done_at, sort_order) VALUES (?,?,?,?,?,?)",
            (did, item, int(data.get("done", False)), data.get("doneBy", ""),
             data.get("doneAt", ""), data.get("sortOrder", 0))
        )
        row = conn.execute("SELECT * FROM setup_checklists WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(_chk(row)), 201


@devices_bp.put("/<int:did>/checklist/<int:cid>")
def update_check(did, cid):
    data = request.get_json(force=True) or {}
    updates = {k: v for k, v in data.items() if k in _CHK_COLS}
    if not updates:
        return jsonify(error="no updatable fields"), 400
    if "done" in updates:
        updates["done"] = int(updates["done"])
    sets = ", ".join(f"{_CHK_COLS[k]}=?" for k in updates)
    vals = list(updates.values()) + [cid, did]
    with get_conn() as conn:
        conn.execute(f"UPDATE setup_checklists SET {sets} WHERE id=? AND device_id=?", vals)
        row = conn.execute("SELECT * FROM setup_checklists WHERE id=?", (cid,)).fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(_chk(row))


@devices_bp.delete("/<int:did>/checklist/<int:cid>")
def delete_check(did, cid):
    with get_conn() as conn:
        conn.execute("DELETE FROM setup_checklists WHERE id=? AND device_id=?", (cid, did))
    return "", 204
