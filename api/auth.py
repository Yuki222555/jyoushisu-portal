from flask import Blueprint, request, jsonify, session
from db import get_conn

auth_bp = Blueprint("auth", __name__)


def _fmt(row):
    d = dict(row)
    return {
        "id": d["id"],
        "name": d["name"],
        "email": d["email"],
        "role": d["role"],
        "avatarColor": d["avatar_color"],
    }


@auth_bp.post("/login")
def login():
    data = request.get_json(force=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    with get_conn() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email=? AND password=?", (email, password)
        ).fetchone()
    if not user:
        return jsonify(error="メールアドレスまたはパスワードが正しくありません"), 401
    session["user_id"] = user["id"]
    return jsonify(_fmt(user))


@auth_bp.get("/me")
def me():
    uid = session.get("user_id")
    if not uid:
        return jsonify(error="unauthorized"), 401
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        session.clear()
        return jsonify(error="unauthorized"), 401
    return jsonify(_fmt(user))


@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@auth_bp.put("/me/password")
def change_password():
    uid = session.get("user_id")
    if not uid:
        return jsonify(error="unauthorized"), 401
    data = request.get_json(force=True) or {}
    new_pw = (data.get("password") or "").strip()
    if not new_pw:
        return jsonify(error="password is required"), 400
    with get_conn() as conn:
        conn.execute("UPDATE users SET password=? WHERE id=?", (new_pw, uid))
    return jsonify(ok=True)


@auth_bp.put("/me/color")
def change_color():
    uid = session.get("user_id")
    if not uid:
        return jsonify(error="unauthorized"), 401
    data = request.get_json(force=True) or {}
    color = (data.get("color") or "").strip()
    if not color:
        return jsonify(error="color is required"), 400
    with get_conn() as conn:
        conn.execute("UPDATE users SET avatar_color=? WHERE id=?", (color, uid))
    return jsonify(ok=True)
