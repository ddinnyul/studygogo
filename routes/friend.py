from flask import Blueprint, render_template, request, redirect, url_for, flash, g, jsonify, abort
from routes.auth import login_required
from models.friend import (
    send_friend_request, get_received_requests,
    respond_to_request, get_friends, is_friend
)
from models.group import shares_group
from models.user import get_user_stats
from models.study import get_studying_status

# 'friend'라는 이름의 Blueprint 생성
friend_bp = Blueprint("friend", __name__, url_prefix="/friends")

# send_friend_request()의 결과 문자열을 사용자에게 보여줄 메시지로 변환
RESULT_MESSAGES = {
    "not_found": ("존재하지 않는 아이디입니다.", "danger"),
    "self": ("자기 자신에게는 친구 신청을 보낼 수 없습니다.", "danger"),
    "exists": ("이미 친구이거나 신청이 진행 중입니다.", "danger"),
    "success": ("친구 신청을 보냈습니다.", "success"),
}


@friend_bp.route("/")
@login_required
def index():
    """
    친구 관리 페이지. 내 친구 목록과 받은 요청 목록을 함께 보여준다.
    """
    friends = get_friends(g.user["id"])
    requests = get_received_requests(g.user["id"])
    return render_template("dashboard/friends.html", friends=friends, requests=requests)


@friend_bp.route("/add", methods=["POST"])
@login_required
def add():
    """
    아이디를 입력받아 친구 신청을 보내는 라우트.
    """
    username = request.form.get("username", "").strip()

    if not username:
        flash("아이디를 입력해주세요.", "danger")
        return redirect(url_for("friend.index"))

    result = send_friend_request(g.user["id"], username)
    message, category = RESULT_MESSAGES[result]
    flash(message, category)
    return redirect(url_for("friend.index"))


@friend_bp.route("/<int:request_id>/accept", methods=["POST"])
@login_required
def accept(request_id):
    """
    받은 친구 요청을 수락하는 라우트.
    """
    if respond_to_request(request_id, g.user["id"], accept=True):
        flash("친구 요청을 수락했습니다.", "success")
    else:
        flash("요청을 처리할 수 없습니다.", "danger")
    return redirect(url_for("friend.index"))


@friend_bp.route("/<int:request_id>/reject", methods=["POST"])
@login_required
def reject(request_id):
    """
    받은 친구 요청을 거절하는 라우트.
    """
    respond_to_request(request_id, g.user["id"], accept=False)
    flash("친구 요청을 거절했습니다.", "info")
    return redirect(url_for("friend.index"))

@friend_bp.route("/<int:user_id>/info")
@login_required
def info(user_id):
    """
    사용자의 프로필 정보(오늘/주간/월간 공부시간, Streak)를 JSON으로 반환하는 API.
    본인, 친구, 또는 같은 그룹 멤버인 경우에만 조회를 허용한다.
    """
    viewer_id = g.user["id"]

    is_self = viewer_id == user_id
    if not is_self and not is_friend(viewer_id, user_id) and not shares_group(viewer_id, user_id):
        abort(403)

    stats = get_user_stats(user_id)
    if stats is None:
        abort(404)

    return jsonify(stats)

@friend_bp.route("/status")
@login_required
def status():
    """
    여러 사용자의 '현재 공부 중' 상태를 한 번에 조회하는 API (실시간 상태 폴링용).
    쿼리 파라미터 ids는 쉼표로 구분된 사용자 id 목록.
    예: /friends/status?ids=3,5,9

    본인 / 친구 / 같은 그룹 멤버가 아닌 id는 조회 결과에서 조용히 제외한다.
    (에러를 내지 않는 이유: 화면에 여러 사람이 섞여 있을 때 한 명 때문에
    전체 폴링이 실패하면 안 되기 때문)
    """
    ids_param = request.args.get("ids", "")

    try:
        requested_ids = [int(x) for x in ids_param.split(",") if x.strip()]
    except ValueError:
        return jsonify({"status": {}})

    viewer_id = g.user["id"]
    allowed_ids = [
        uid for uid in requested_ids
        if uid == viewer_id or is_friend(viewer_id, uid) or shares_group(viewer_id, uid)
    ]

    status_map = get_studying_status(allowed_ids)

    # 딕셔너리 키가 int면 JSON에서는 자동으로 문자열 키가 되므로,
    # 프론트엔드에서 다루기 쉽게 미리 문자열로 변환해서 넘겨준다.
    return jsonify({
        "status": {str(uid): info for uid, info in status_map.items()}
    })