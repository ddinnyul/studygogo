from flask import Blueprint, render_template, request, redirect, url_for, flash, g, jsonify
from routes.auth import login_required
from datetime import date, datetime
from models.study import (
    get_subjects_by_user, create_subject, delete_subject,
    get_ongoing_record, start_study, stop_study,
    get_records_by_user, get_records_by_date,
    get_record_by_id, create_manual_record, update_record, delete_record
)
from models.goal import get_goal, set_goal

# 'study'라는 이름의 Blueprint 생성
study_bp = Blueprint("study", __name__, url_prefix="/study")


@study_bp.route("/subjects", methods=["GET", "POST"])
@login_required
def subjects():
    """
    과목 관리 페이지.
    GET: 등록된 과목 목록을 보여줌
    POST: 새 과목을 등록함
    """
    if request.method == "POST":
        name = request.form.get("name", "").strip()

        if not name:
            flash("과목 이름을 입력해주세요.", "danger")
        elif create_subject(g.user["id"], name):
            flash(f"'{name}' 과목이 등록되었습니다.", "success")
        else:
            flash("이미 등록된 과목입니다.", "danger")

        return redirect(url_for("study.subjects"))

    # 현재 로그인한 사용자의 과목 목록 조회
    subject_list = get_subjects_by_user(g.user["id"])
    return render_template("dashboard/subjects.html", subjects=subject_list)


@study_bp.route("/subjects/<int:subject_id>/delete", methods=["POST"])
@login_required
def delete_subject_route(subject_id):
    """
    과목을 삭제하는 라우트.
    URL의 <int:subject_id>는 삭제할 과목의 id를 의미한다.
    """
    delete_subject(subject_id, g.user["id"])
    flash("과목이 삭제되었습니다.", "success")
    return redirect(url_for("study.subjects"))



@study_bp.route("/start", methods=["POST"])
@login_required
def start():
    """
    공부 시작을 처리하는 API 라우트.
    프론트엔드(JavaScript)에서 fetch로 호출하며, JSON으로 결과를 반환한다.
    """
    subject_id = request.form.get("subject_id", type=int)

    if not subject_id:
        return jsonify({"success": False, "message": "과목을 선택해주세요."}), 400

    record_id = start_study(g.user["id"], subject_id)

    if record_id is None:
        return jsonify({"success": False, "message": "이미 진행 중인 공부가 있습니다."}), 400

    # 방금 시작한 기록 정보를 다시 조회해서 시작 시각을 프론트로 전달
    record = get_ongoing_record(g.user["id"])

    return jsonify({
        "success": True,
        "message": "공부를 시작합니다.",
        "start_time": record["start_time"],
        "subject_name": record["subject_name"],
    })


@study_bp.route("/stop", methods=["POST"])
@login_required
def stop():
    """
    공부 종료를 처리하는 API 라우트.
    """
    duration = stop_study(g.user["id"])

    if duration is None:
        return jsonify({"success": False, "message": "진행 중인 공부가 없습니다."}), 400

    return jsonify({
        "success": True,
        "message": "공부를 종료했습니다.",
        "duration_seconds": duration,
    })


@study_bp.route("/status")
@login_required
def status():
    """
    현재 진행 중인 공부가 있는지 확인하는 API 라우트.
    대시보드 페이지가 로드될 때 이 API를 호출해서
    "이미 공부 중이었다면" 타이머를 이어서 보여준다 (새로고침 대응).
    """
    record = get_ongoing_record(g.user["id"])

    if record is None:
        return jsonify({"ongoing": False})

    return jsonify({
        "ongoing": True,
        "start_time": record["start_time"],
        "subject_id": record["subject_id"],
        "subject_name": record["subject_name"],
    })


@study_bp.route("/records")
@login_required
def records():
    """
    공부 기록 목록 페이지.
    쿼리 파라미터로 날짜(date)가 넘어오면 그 날짜의 기록만,
    없으면 최근 기록 전체(최대 50개)를 보여준다.
    """
    selected_date = request.args.get("date", "")

    if selected_date:
        record_list = get_records_by_date(g.user["id"], selected_date)
    else:
        record_list = get_records_by_user(g.user["id"])

    # 기록 추가/수정 모달의 과목 선택 드롭다운에 사용
    subject_list = get_subjects_by_user(g.user["id"])

    return render_template(
        "dashboard/records.html",
        records=record_list,
        selected_date=selected_date,
        today=date.today().isoformat(),
        subjects=subject_list,
    )

@study_bp.route("/goal", methods=["GET", "POST"])
@login_required
def goal():
    """
    목표 공부 시간 설정 페이지.
    GET: 현재 설정된 목표를 보여줌
    POST: 새로운 목표를 저장함
    """
    if request.method == "POST":
        target_minutes = request.form.get("target_minutes", type=int)

        if not target_minutes or target_minutes <= 0:
            flash("올바른 목표 시간을 입력해주세요.", "danger")
        else:
            set_goal(g.user["id"], target_minutes)
            flash("목표 공부 시간이 설정되었습니다.", "success")

        return redirect(url_for("study.goal"))

    current_goal = get_goal(g.user["id"])
    return render_template("dashboard/goal.html", goal=current_goal)

def _parse_datetime_local(value):
    """
    HTML <input type="datetime-local">에서 넘어온 "YYYY-MM-DDTHH:MM" 형식의
    문자열을 datetime 객체로 변환하는 내부 헬퍼 함수.
    형식이 올바르지 않으면 None을 반환한다.
    """
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M")
    except (ValueError, TypeError):
        return None


@study_bp.route("/records/add", methods=["POST"])
@login_required
def add_record():
    """
    시작/종료 시각을 직접 입력해서 공부 기록을 추가하는 라우트.
    타이머 없이 지난 공부를 나중에 기록할 때 사용한다.
    """
    subject_id = request.form.get("subject_id", type=int)
    start_time = _parse_datetime_local(request.form.get("start_time", ""))
    end_time = _parse_datetime_local(request.form.get("end_time", ""))

    if not subject_id or start_time is None or end_time is None:
        flash("과목과 시작/종료 시각을 모두 올바르게 입력해주세요.", "danger")
        return redirect(url_for("study.records"))

    result = create_manual_record(g.user["id"], subject_id, start_time, end_time)

    if result == "invalid_range":
        flash("종료 시각은 시작 시각보다 늦어야 합니다.", "danger")
    else:
        flash("공부 기록을 추가했습니다.", "success")

    return redirect(url_for("study.records"))


@study_bp.route("/records/<int:record_id>/edit", methods=["POST"])
@login_required
def edit_record(record_id):
    """
    기존 공부 기록의 과목/시작 시각/종료 시각을 수정하는 라우트.
    """
    subject_id = request.form.get("subject_id", type=int)
    start_time = _parse_datetime_local(request.form.get("start_time", ""))
    end_time = _parse_datetime_local(request.form.get("end_time", ""))

    if not subject_id or start_time is None or end_time is None:
        flash("과목과 시작/종료 시각을 모두 올바르게 입력해주세요.", "danger")
        return redirect(url_for("study.records"))

    result = update_record(record_id, g.user["id"], subject_id, start_time, end_time)

    RESULT_MESSAGES = {
        "not_found": ("수정할 수 있는 기록이 아닙니다.", "danger"),
        "invalid_range": ("종료 시각은 시작 시각보다 늦어야 합니다.", "danger"),
        "success": ("공부 기록을 수정했습니다.", "success"),
    }
    message, category = RESULT_MESSAGES[result]
    flash(message, category)
    return redirect(url_for("study.records"))


@study_bp.route("/records/<int:record_id>/delete", methods=["POST"])
@login_required
def delete_record_route(record_id):
    """
    공부 기록을 삭제하는 라우트. 본인 기록만 삭제 가능하다.
    """
    delete_record(record_id, g.user["id"])
    flash("공부 기록을 삭제했습니다.", "success")
    return redirect(url_for("study.records"))