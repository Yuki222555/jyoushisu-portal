from datetime import datetime
from flask import Blueprint, request, jsonify
from extensions import db
from models.models import Smartphone

smartphones_bp = Blueprint("smartphones", __name__)


def phone_dict(s):
    return {
        "id": s.id,
        "assetNo": s.asset_no,
        "maker": s.maker,
        "model": s.model,
        "assignedUser": s.assigned_user,
        "phoneNumber": s.phone_number,
        "carrier": s.carrier,
        "simNo": s.sim_no,
        "status": s.status,
        "notes": s.notes,
        "createdAt": s.created_at.isoformat(),
        "updatedAt": s.updated_at.isoformat(),
    }


@smartphones_bp.route("", methods=["GET"])
def get_smartphones():
    items = Smartphone.query.order_by(Smartphone.asset_no).all()
    return jsonify([phone_dict(s) for s in items])


@smartphones_bp.route("", methods=["POST"])
def add_smartphone():
    data = request.json or {}
    s = Smartphone(**_fields(data))
    db.session.add(s)
    db.session.commit()
    return jsonify(phone_dict(s)), 201


@smartphones_bp.route("/<int:sid>", methods=["PUT"])
def update_smartphone(sid):
    s = Smartphone.query.get_or_404(sid)
    data = request.json or {}
    for col, val in _fields(data).items():
        setattr(s, col, val)
    s.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(phone_dict(s))


@smartphones_bp.route("/<int:sid>", methods=["DELETE"])
def delete_smartphone(sid):
    s = Smartphone.query.get_or_404(sid)
    db.session.delete(s)
    db.session.commit()
    return "", 204


def _fields(data):
    return {
        "asset_no": data.get("assetNo"),
        "maker": data.get("maker"),
        "model": data.get("model"),
        "assigned_user": data.get("assignedUser"),
        "phone_number": data.get("phoneNumber"),
        "carrier": data.get("carrier"),
        "sim_no": data.get("simNo"),
        "status": data.get("status", "未着手"),
        "notes": data.get("notes"),
    }
