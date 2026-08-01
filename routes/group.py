from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort, jsonify
from routes.auth import login_required
from models.group import (
    create_group, join_group_by_code, join_group_by_id,
    get_groups_by_user, get_public_groups,
    get_group_if_member, get_group_members_with_today_seconds,
    delete_group, remove_member
)
from models.chat import send_message, get_recent_messages, get_messages_after


group_bp = Blueprint("group", __name__, url_prefix="/groups")

# join 함수들의 결과 문자열을 사용자 메시지로 변환
JOIN_RESULT_MESSAGES = {
    "not_found": ("존재하지 않는 그룹이거나 초대 코드가 올바르지 않습니다.", "danger"),
    "already_member": ("이미 가입된 그룹입니다.", "danger"),
    "wrong_password": ("비밀번호가 올바르지 않습니다.", "danger"),
    "success": ("그룹에 참여했습니다!", "success"),
}


@group_bp.route("/")
@login_required
def index():
    """
    내가 속한 스터디 그룹 목록 + 공개 그룹 둘러보기 목록을 보여주는 페이지.
    """
    groups = get_groups_by_user(g.user["id"])
    public_groups = get_public_groups(g.user["id"])
    return render_template("dashboard/groups.html", groups=groups, public_groups=public_groups)


@group_bp.route("/create", methods=["POST"])
@login_required
def create():
    """
    새로운 스터디 그룹을 생성하는 라우트.
    모달 폼에서 이름/설명/공개여부/비밀번호를 함께 받는다.
    """
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    is_public = request.form.get("is_public") == "1"
    password = request.form.get("password", "").strip()

    if not name:
        flash("그룹 이름을 입력해주세요.", "danger")
        return redirect(url_for("group.index"))

    group_id = create_group(g.user["id"], name, description, is_public, password)
    flash(f"'{name}' 그룹이 생성되었습니다.", "success")
    return redirect(url_for("group.detail", group_id=group_id))


@group_bp.route("/join", methods=["POST"])
@login_required
def join():
    """
    초대 코드로 스터디 그룹에 참여하는 라우트.
    """
    invite_code = request.form.get("invite_code", "").strip()
    password = request.form.get("password", "").strip()

    if not invite_code:
        flash("초대 코드를 입력해주세요.", "danger")
        return redirect(url_for("group.index"))

    result = join_group_by_code(g.user["id"], invite_code, password)
    message, category = JOIN_RESULT_MESSAGES[result]
    flash(message, category)
    return redirect(url_for("group.index"))


@group_bp.route("/<int:group_id>/join", methods=["POST"])
@login_required
def join_public(group_id):
    """
    '공개 그룹 둘러보기' 목록에서 바로 참여하는 라우트.
    """
    password = request.form.get("password", "").strip()

    result = join_group_by_id(g.user["id"], group_id, password)
    message, category = JOIN_RESULT_MESSAGES[result]
    flash(message, category)
    return redirect(url_for("group.index"))


@group_bp.route("/<int:group_id>")
@login_required
def detail(group_id):
    """
    스터디 그룹 상세 페이지. 그룹 멤버 목록, 오늘 공부 시간 랭킹, 채팅을 보여준다.
    """
    group = get_group_if_member(group_id, g.user["id"])

    if group is None:
        abort(404)

    members = get_group_members_with_today_seconds(group_id)

    # 랭킹 막대 그래프에 사용할 최댓값(가장 오래 공부한 멤버의 시간)
    max_seconds = max((m["today_seconds"] for m in members), default=0)

    # 채팅창에 처음 보여줄 최근 메시지 목록
    chat_messages = get_recent_messages(group_id)

    return render_template(
        "dashboard/group_detail.html",
        group=group,
        members=members,
        user=g.user,
        max_seconds=max_seconds,
        chat_messages=chat_messages,
    )

@group_bp.route("/<int:group_id>/delete", methods=["POST"])
@login_required
def delete(group_id):
    """
    스터디 그룹을 삭제하는 라우트. 방장만 삭제 가능하다.
    """
    if delete_group(group_id, g.user["id"]):
        flash("그룹이 삭제되었습니다.", "success")
        return redirect(url_for("group.index"))
    else:
        flash("그룹을 삭제할 권한이 없습니다.", "danger")
        return redirect(url_for("group.detail", group_id=group_id))



@group_bp.route("/<int:group_id>/kick/<int:target_user_id>", methods=["POST"])
@login_required
def kick(group_id, target_user_id):
    """
    그룹 멤버를 추방하는 라우트. 방장만 사용할 수 있다.
    """
    result = remove_member(group_id, g.user["id"], target_user_id)

    KICK_MESSAGES = {
        "not_owner": ("추방 권한이 없습니다.", "danger"),
        "cannot_kick_self": ("방장 자기 자신은 추방할 수 없습니다.", "danger"),
        "not_member": ("이미 그룹에 없는 멤버입니다.", "danger"),
        "success": ("멤버를 추방했습니다.", "success"),
    }
    message, category = KICK_MESSAGES[result]
    flash(message, category)
    return redirect(url_for("group.detail", group_id=group_id))

@group_bp.route("/<int:group_id>/chat/send", methods=["POST"])
@login_required
def chat_send(group_id):
    """
    그룹 채팅 메시지를 전송하는 API 라우트.
    """
    group = get_group_if_member(group_id, g.user["id"])
    if group is None:
        abort(404)

    message = request.form.get("message", "").strip()

    if not message:
        return jsonify({"success": False, "message": "메시지를 입력해주세요."}), 400

    # 메시지가 너무 길면 잘라서 저장 (DB 용량 및 화면 깨짐 방지)
    message = message[:500]

    message_id = send_message(group_id, g.user["id"], message)
    return jsonify({"success": True, "message_id": message_id})


@group_bp.route("/<int:group_id>/chat/messages")
@login_required
def chat_messages(group_id):
    """
    그룹 채팅의 새 메시지를 확인하는 API 라우트 (폴링용).
    쿼리 파라미터 after_id 이후에 생긴 메시지만 반환한다.

    예: /groups/3/chat/messages?after_id=42
    """
    group = get_group_if_member(group_id, g.user["id"])
    if group is None:
        abort(404)

    after_id = request.args.get("after_id", type=int, default=0)
    messages = get_messages_after(group_id, after_id)

    return jsonify({
        "messages": [
            {
                "id": m["id"],
                "user_id": m["user_id"],
                "nickname": m["nickname"],
                "message": m["message"],
                "created_at": m["created_at"],
            }
            for m in messages
        ]
    })