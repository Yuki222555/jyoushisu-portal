from datetime import datetime
from flask import Blueprint, request, jsonify, abort
from extensions import db
from models.models import Device, SetupChecklist

devices_bp = Blueprint("devices", __name__)


def device_dict(d, include_checklist=False):
    obj = {
        "id": d.id,
        "assetNo": d.asset_no,
        "deviceType": d.device_type,
        "maker": d.maker,
        "model": d.model,
        "serial": d.serial,
        "os": d.os,
        "cpu": d.cpu,
        "ram": d.ram,
        "storage": d.storage,
        "assignedUser": d.assigned_user,
        "location": d.location,
        "status": d.status,
        "purchasedAt": d.purchased_at,
        "warrantyUntil": d.warranty_until,
        "notes": d.notes,
        "createdAt": d.created_at.isoformat(),
        "updatedAt": d.updated_at.isoformat(),
    }
    if include_checklist:
        obj["checklist"] = [
            {"id": c.id, "item": c.item, "done": c.done,
             "doneBy": c.done_by, "doneAt": c.done_at.isoformat() if c.done_at else None}
            for c in sorted(d.checklists, key=lambda x: x.sort_order)
        ]
    return obj


@devices_bp.route("", methods=["GET"])
def get_devices():
    devices = Device.query.order_by(Device.asset_no).all()
    return jsonify([device_dict(d) for d in devices])


@devices_bp.route("/<int:did>", methods=["GET"])
def get_device(did):
    d = Device.query.get_or_404(did)
    return jsonify(device_dict(d, include_checklist=True))


@devices_bp.route("", methods=["POST"])
def add_device():
    data = request.json or {}
    d = Device(**_device_fields(data))
    db.session.add(d)
    db.session.commit()
    return jsonify(device_dict(d)), 201


@devices_bp.route("/<int:did>", methods=["PUT"])
def update_device(did):
    d = Device.query.get_or_404(did)
    data = request.json or {}
    for col, val in _device_fields(data).items():
        setattr(d, col, val)
    d.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(device_dict(d))


@devices_bp.route("/<int:did>", methods=["DELETE"])
def delete_device(did):
    d = Device.query.get_or_404(did)
    db.session.delete(d)
    db.session.commit()
    return "", 204


# ── セットアップチェックリスト ──────────────────────────────────────────────

@devices_bp.route("/<int:did>/checklist", methods=["POST"])
def add_checklist_item(did):
    Device.query.get_or_404(did)
    data = request.json or {}
    c = SetupChecklist(device_id=did, item=data.get("item",""), sort_order=data.get("sortOrder",0))
    db.session.add(c)
    db.session.commit()
    return jsonify({"id": c.id, "item": c.item, "done": c.done}), 201


@devices_bp.route("/<int:did>/checklist/<int:cid>", methods=["PUT"])
def update_checklist_item(did, cid):
    c = SetupChecklist.query.filter_by(id=cid, device_id=did).first_or_404()
    data = request.json or {}
    if "done" in data:
        c.done = data["done"]
        c.done_by = data.get("doneBy")
        c.done_at = datetime.utcnow() if data["done"] else None
    if "item" in data:
        c.item = data["item"]
    db.session.commit()
    return jsonify({"id": c.id, "item": c.item, "done": c.done})


@devices_bp.route("/<int:did>/checklist/<int:cid>", methods=["DELETE"])
def delete_checklist_item(did, cid):
    c = SetupChecklist.query.filter_by(id=cid, device_id=did).first_or_404()
    db.session.delete(c)
    db.session.commit()
    return "", 204


def _device_fields(data):
    return {
        "asset_no": data.get("assetNo"),
        "device_type": data.get("deviceType", "PC"),
        "maker": data.get("maker"),
        "model": data.get("model"),
        "serial": data.get("serial"),
        "os": data.get("os"),
        "cpu": data.get("cpu"),
        "ram": data.get("ram"),
        "storage": data.get("storage"),
        "assigned_user": data.get("assignedUser"),
        "location": data.get("location"),
        "status": data.get("status", "使用中"),
        "purchased_at": data.get("purchasedAt"),
        "warranty_until": data.get("warrantyUntil"),
        "notes": data.get("notes"),
    }
