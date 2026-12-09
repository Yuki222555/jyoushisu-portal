from flask import Blueprint, request, jsonify, session
import os
import json

lw_bp = Blueprint("lineworks", __name__)

# LINE WORKS API credentials (set via environment variables)
LW_CLIENT_ID = os.environ.get("LW_CLIENT_ID", "")
LW_SERVICE_ACCOUNT = os.environ.get("LW_SERVICE_ACCOUNT", "")
LW_PRIVATE_KEY = os.environ.get("LW_PRIVATE_KEY", "")
LW_DOMAIN_ID = os.environ.get("LW_DOMAIN_ID", "")
LW_CALENDAR_ID = os.environ.get("LW_CALENDAR_ID", "primary")


@lw_bp.post("/sync")
def lw_sync():
    if not session.get("user_id"):
        return jsonify(error="unauthorized"), 401

    data = request.get_json(force=True) or {}
    events = data.get("events", [])
    person = data.get("person", "")
    date = data.get("date", "")

    if not events:
        return jsonify(error="イベントが0件です"), 400

    # Check if LINE WORKS credentials are configured
    if not LW_CLIENT_ID or not LW_SERVICE_ACCOUNT or not LW_PRIVATE_KEY:
        return jsonify(
            error="LINE WORKS APIが設定されていません",
            message=(
                "サーバーの環境変数に以下を設定してください:\n"
                "  LW_CLIENT_ID, LW_SERVICE_ACCOUNT, LW_PRIVATE_KEY, LW_DOMAIN_ID"
            ),
            setup_required=True,
        ), 503

    # ── Actual LINE WORKS Calendar API call ─────────────────────────────
    # TODO: Implement when credentials are available
    # 1. Generate JWT token
    # 2. Exchange for access_token via auth.worksmobile.com
    # 3. POST each event to /v1.0/users/{userId}/calendars/{calendarId}/events
    # ────────────────────────────────────────────────────────────────────

    # Placeholder response (replace with actual API call)
    return jsonify(
        message=f"{len(events)}件の予定を LINE WORKS カレンダーに登録しました",
        events_count=len(events),
        person=person,
        date=date,
    )


@lw_bp.get("/status")
def lw_status():
    configured = bool(LW_CLIENT_ID and LW_SERVICE_ACCOUNT and LW_PRIVATE_KEY)
    return jsonify(configured=configured)
