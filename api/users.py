from flask import Blueprint, request, jsonify, session
from db import get_conn

users_bp = Blueprint("users", __name__)


def _require_admin():
    uid = session.get("user_id")
    if not uid:
        return None, (jsonify(error="unauthorized"), 401)
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user or user["role"] != "admin":
        return None, (jsonify(error="forbidden"), 403)
    return dict(user), None


def _fmt(row):
    d = dict(row)
    return {
        "id": d["id"],
        "name": d["name"],
        "email": d["email"],
        "role": d["role"],
        "password": d["password"],
        "avatarColor": d["avatar_color"],
        "createdAt": d["created_at"],
    }


@users_bp.get("")
def list_users():
    _, err = _require_admin()
    if err:
        return err
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    return jsonify([_fmt(r) for r in rows])


@users_bp.post("")
def add_user():
    _, err = _require_admin()
    if err:
        return err
    data = request.get_json(force=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "sys5100").strip()
    role = data.get("role", "user")
    if not name or not email:
        return jsonify(error="name and email are required"), 400
    try:
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
                (name, email, password, role)
            )
            row = conn.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
        return jsonify(_fmt(row)), 201
    except Exception as e:
        if "UNIQUE" in str(e):
            return jsonify(error="このメールアドレスは既に登録されています"), 409
        raise


@users_bp.put("/<int:uid>")
def update_user(uid):
    admin, err = _require_admin()
    if err:
        return err
    data = request.get_json(force=True) or {}
    fields = {}
    if "name" in data:
        fields["name"] = (data["name"] or "").strip()
    if "email" in data:
        fields["email"] = (data["email"] or "").strip().lower()
    if "password" in data and data["password"]:
        fields["password"] = (data["password"] or "").strip()
    if "role" in data:
        fields["role"] = data["role"]
    if not fields:
        return jsonify(error="no updatable fields"), 400
    sets = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [uid]
    try:
        with get_conn() as conn:
            conn.execute(f"UPDATE users SET {sets} WHERE id=?", vals)
            row = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not row:
            return jsonify(error="not found"), 404
        return jsonify(_fmt(row))
    except Exception as e:
        if "UNIQUE" in str(e):
            return jsonify(error="このメールアドレスは既に登録されています"), 409
        raise


@users_bp.delete("/<int:uid>")
def delete_user(uid):
    admin, err = _require_admin()
    if err:
        return err
    if admin["id"] == uid:
        return jsonify(error="自分自身は削除できません"), 400
    with get_conn() as conn:
        conn.execute("DELETE FROM users WHERE id=?", (uid,))
    return "", 204
