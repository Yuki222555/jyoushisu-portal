from flask import Blueprint, request, jsonify, session
import os
import json
import time
import base64
import urllib.request
import urllib.parse
import urllib.error

lw_bp = Blueprint("lineworks", __name__)

# LINE WORKS Developer Console で発行した値を環境変数で設定
LW_CLIENT_ID     = os.environ.get("LW_CLIENT_ID", "")
LW_CLIENT_SECRET = os.environ.get("LW_CLIENT_SECRET", "")
LW_SERVICE_ACCOUNT = os.environ.get("LW_SERVICE_ACCOUNT", "")
LW_PRIVATE_KEY   = os.environ.get("LW_PRIVATE_KEY", "")   # PEM形式 (\\n → \n に自動変換)
LW_DOMAIN_ID     = os.environ.get("LW_DOMAIN_ID", "")
LW_CALENDAR_ID   = os.environ.get("LW_CALENDAR_ID", "primary")
# 担当者名 → LINE WORKS ユーザーID の JSON マップ
# 例: {"花木": "hanaki@example.com", "小島": "kojima@example.com"}
LW_USER_MAP      = os.environ.get("LW_USER_MAP", "{}")

_TOKEN_URL   = "https://auth.worksmobile.com/oauth2/v2.0/token"
_EVENTS_URL  = "https://www.worksapis.com/v1.0/users/{user_id}/calendars/{cal_id}/events"
_MEMBERS_URL = "https://www.worksapis.com/v1.0/users"


# ── JWT (RS256) ───────────────────────────────────────────────────────────────

def _b64url(data):
    if isinstance(data, dict):
        data = json.dumps(data, separators=(",", ":")).encode()
    elif isinstance(data, str):
        data = data.encode()
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _make_jwt():
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
        from cryptography.hazmat.backends import default_backend
    except ImportError:
        raise RuntimeError(
            "cryptography パッケージが未インストールです。"
            "サーバーで `pip install cryptography` を実行してください。"
        )

    # 環境変数中の \\n リテラルを実改行に変換
    pem = LW_PRIVATE_KEY.replace("\\n", "\n")
    if not pem.startswith("-----"):
        raise ValueError("LW_PRIVATE_KEY が PEM 形式ではありません")

    private_key = serialization.load_pem_private_key(
        pem.encode(), password=None, backend=default_backend()
    )

    now = int(time.time())
    header  = {"alg": "RS256", "typ": "JWT"}
    payload = {
        "iss": LW_CLIENT_ID,
        "sub": LW_SERVICE_ACCOUNT,
        "iat": now,
        "exp": now + 3600,
    }

    signing_input = f"{_b64url(header)}.{_b64url(payload)}".encode()
    signature = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{signing_input.decode()}.{_b64url(signature)}"


# ── Token exchange ────────────────────────────────────────────────────────────

def _get_access_token():
    jwt_token = _make_jwt()
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "client_id":  LW_CLIENT_ID,
        "client_secret": LW_CLIENT_SECRET,
        "assertion":  jwt_token,
        "scope":      "calendar",
    }).encode()

    req = urllib.request.Request(
        _TOKEN_URL,
        data=body,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        raise RuntimeError(f"トークン取得失敗 ({e.code}): {err[:200]}")

    if "access_token" not in data:
        raise RuntimeError(f"access_token がレスポンスに含まれません: {data}")
    return data["access_token"]


# ── Calendar event POST ───────────────────────────────────────────────────────

def _post_event(user_id, event, access_token):
    url = _EVENTS_URL.format(user_id=user_id, cal_id=LW_CALENDAR_ID)
    body = json.dumps({
        "summary": event["summary"],
        "start": {
            "dateTime": event["start"],   # 例: "2026-12-09T09:00:00+09:00"
            "timeZone": "Asia/Tokyo",
        },
        "end": {
            "dateTime": event["end"],
            "timeZone": "Asia/Tokyo",
        },
        "description": f"カテゴリ: {event['category']}" if event.get("category") else "",
    }).encode()

    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type":  "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read()), None
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        return None, f"{event['summary']}: HTTP {e.code} – {err[:150]}"


# ── Routes ───────────────────────────────────────────────────────────────────

@lw_bp.post("/sync")
def lw_sync():
    if not session.get("user_id"):
        return jsonify(error="unauthorized"), 401

    data   = request.get_json(force=True) or {}
    events = data.get("events", [])
    person = data.get("person", "")
    date   = data.get("date", "")

    if not events:
        return jsonify(error="イベントが0件です"), 400

    if not LW_CLIENT_ID or not LW_SERVICE_ACCOUNT or not LW_PRIVATE_KEY:
        return jsonify(
            error="LINE WORKS APIが設定されていません",
            message=(
                "サーバーの環境変数に以下を設定してください:\n"
                "  LW_CLIENT_ID, LW_CLIENT_SECRET, LW_SERVICE_ACCOUNT,\n"
                "  LW_PRIVATE_KEY, LW_DOMAIN_ID, LW_USER_MAP"
            ),
            setup_required=True,
        ), 503

    # 担当者名 → LINE WORKS ユーザーID を解決
    try:
        user_map = json.loads(LW_USER_MAP)
    except json.JSONDecodeError:
        user_map = {}

    user_id = user_map.get(person) or LW_SERVICE_ACCOUNT

    try:
        access_token = _get_access_token()
    except Exception as e:
        return jsonify(error=f"認証エラー: {e}"), 500

    created, errors = [], []
    for ev in events:
        result, err = _post_event(user_id, ev, access_token)
        if err:
            errors.append(err)
        else:
            created.append(ev["summary"])

    if errors and not created:
        return jsonify(
            error="すべてのイベント登録に失敗しました",
            details=errors,
        ), 500

    msg = f"{len(created)}件の予定を LINE WORKS カレンダーに登録しました"
    if errors:
        msg += f"（{len(errors)}件は失敗: {errors[0]}）"

    return jsonify(
        message=msg,
        created=len(created),
        failed=len(errors),
        user_id=user_id,
        date=date,
    )


@lw_bp.get("/status")
def lw_status():
    configured = bool(LW_CLIENT_ID and LW_SERVICE_ACCOUNT and LW_PRIVATE_KEY)
    user_map_ok = bool(LW_USER_MAP and LW_USER_MAP != "{}")
    return jsonify(
        configured=configured,
        user_map_set=user_map_ok,
        calendar_id=LW_CALENDAR_ID,
    )
