from datetime import datetime
from flask import Blueprint, request, jsonify
from extensions import db
from models.models import MeetingNote

meetings_bp = Blueprint("meetings", __name__)


def meeting_dict(m):
    return {
        "id": m.id,
        "title": m.title,
        "date": m.date,
        "attendees": m.attendees,
        "content": m.content,
        "decisions": m.decisions,
        "actionItems": m.action_items,
        "createdAt": m.created_at.isoformat(),
        "updatedAt": m.updated_at.isoformat(),
    }


@meetings_bp.route("", methods=["GET"])
def get_meetings():
    items = MeetingNote.query.order_by(MeetingNote.date.desc()).all()
    return jsonify([meeting_dict(m) for m in items])


@meetings_bp.route("", methods=["POST"])
def add_meeting():
    data = request.json or {}
    m = MeetingNote(
        title=data.get("title", ""),
        date=data.get("date"),
        attendees=data.get("attendees"),
        content=data.get("content"),
        decisions=data.get("decisions"),
        action_items=data.get("actionItems"),
    )
    db.session.add(m)
    db.session.commit()
    return jsonify(meeting_dict(m)), 201


@meetings_bp.route("/<int:mid>", methods=["PUT"])
def update_meeting(mid):
    m = MeetingNote.query.get_or_404(mid)
    data = request.json or {}
    for js_key, col in [("title","title"),("date","date"),("attendees","attendees"),
                         ("content","content"),("decisions","decisions"),
                         ("actionItems","action_items")]:
        if js_key in data:
            setattr(m, col, data[js_key])
    m.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(meeting_dict(m))


@meetings_bp.route("/<int:mid>", methods=["DELETE"])
def delete_meeting(mid):
    m = MeetingNote.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    return "", 204
