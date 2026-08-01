from flask import Blueprint, request, jsonify, g, current_app
from routes.auth import login_required
from models.push import save_subscription, delete_subscription

# 'push'라는 이름의 Blueprint 생성 (Web Push 구독 관리 전용)
push_bp = Blueprint("push", __name__, url_prefix="/push")


@push_bp.route("/vapid-public-key")
def vapid_public_key():
    """
    프론트엔드(push.js)가 브라우저에 구독을 요청할 때 필요한
    VAPID 공개키를 내려주는 라우트. 로그인 여부와 상관없이 조회 가능하다
    (공개키이므로 노출되어도 안전함).
    """
    return jsonify({"publicKey": current_app.config.get("VAPID_PUBLIC_KEY", "")})


@push_bp.route("/subscribe", methods=["POST"])
@login_required
def subscribe():
    """
    브라우저가 생성한 push 구독 정보를 저장하는 라우트.
    프론트엔드에서 Notification 권한을 얻은 뒤,
    PushManager.subscribe()로 만든 구독 객체를 그대로 JSON으로 전달받는다.

    기대하는 요청 body 형태:
    {
        "endpoint": "https://fcm.googleapis.com/...",
        "keys": { "p256dh": "...", "auth": "..." }
    }
    """
    data = request.get_json(silent=True) or {}
    endpoint = data.get("endpoint")
    keys = data.get("keys", {})
    p256dh = keys.get("p256dh")
    auth = keys.get("auth")

    if not endpoint or not p256dh or not auth:
        return jsonify({"success": False, "message": "구독 정보가 올바르지 않습니다."}), 400

    save_subscription(g.user["id"], endpoint, p256dh, auth)
    return jsonify({"success": True})


@push_bp.route("/unsubscribe", methods=["POST"])
@login_required
def unsubscribe():
    """
    사용자가 알림을 끄거나, 브라우저에서 구독이 해제됐을 때
    서버에 저장된 구독 정보도 함께 지우는 라우트.
    """
    data = request.get_json(silent=True) or {}
    endpoint = data.get("endpoint")

    if endpoint:
        delete_subscription(endpoint)

    return jsonify({"success": True})
