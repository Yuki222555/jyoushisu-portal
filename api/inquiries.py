from datetime import datetime
from flask import Blueprint, request, jsonify
from extensions import db
from models.models import Inquiry

inquiries_bp = Blueprint("inquiries", __name__)


def inq_dict(i):
    return {
        "id": i.id,
        "title": i.title,
        "content": i.content,
        "requester": i.requester,
        "assignee": i.assignee,
        "status": i.status,
        "priority": i.priority,
        "notes": i.notes,
        "createdAt": i.created_at.isoformat(),
        "updatedAt": i.updated_at.isoformat(),
        "resolvedAt": i.resolved_at.isoformat() if i.resolved_at else None,
    }


@inquiries_bp.route("", methods=["GET"])
def get_inquiries():
    status = request.args.get("status")
    q = Inquiry.query
    if status:
        q = q.filter_by(status=status)
    items = q.order_by(Inquiry.created_at.desc()).all()
    return jsonify([inq_dict(i) for i in items])


@inquiries_bp.route("", methods=["POST"])
def add_inquiry():
    data = request.json or {}
    i = Inquiry(
        title=data.get("title", ""),
        content=data.get("content"),
        requester=data.get("requester"),
        assignee=data.get("assignee"),
        status=data.get("status", "未対応"),
        priority=data.get("priority", "普通"),
        notes=data.get("notes"),
    )
    db.session.add(i)
    db.session.commit()
    return jsonify(inq_dict(i)), 201


@inquiries_bp.route("/<int:iid>", methods=["PUT"])
def update_inquiry(iid):
    i = Inquiry.query.get_or_404(iid)
    data = request.json or {}
    for js_key, col in [("title","title"),("content","content"),("requester","requester"),
                         ("assignee","assignee"),("status","status"),
                         ("priority","priority"),("notes","notes")]:
        if js_key in data:
            setattr(i, col, data[js_key])
    if data.get("status") == "解決済" and not i.resolved_at:
        i.resolved_at = datetime.utcnow()
    elif data.get("status") and data["status"] != "解決済":
        i.resolved_at = None
    i.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(inq_dict(i))


@inquiries_bp.route("/<int:iid>", methods=["DELETE"])
def delete_inquiry(iid):
    i = Inquiry.query.get_or_404(iid)
    db.session.delete(i)
    db.session.commit()
    return "", 204
