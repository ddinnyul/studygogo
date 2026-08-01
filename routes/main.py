from flask import Blueprint, render_template, g
from routes.auth import login_required
from models.study import (
    get_subjects_by_user,
    get_total_seconds_today,
    get_total_seconds_this_week,
    get_total_seconds_this_month,
    get_current_streak,
)
from models.goal import get_goal
from utils.analysis import get_weekly_chart_data, get_subject_ratio_data

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """
    메인 페이지를 보여주는 함수.
    """
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    """
    로그인한 사용자의 대시보드 페이지를 보여주는 함수.
    """
    subjects = get_subjects_by_user(g.user["id"])

    today_seconds = get_total_seconds_today(g.user["id"])
    week_seconds = get_total_seconds_this_week(g.user["id"])
    month_seconds = get_total_seconds_this_month(g.user["id"])

    # 목표 달성률 계산
    goal = get_goal(g.user["id"])
    if goal:
        target_seconds = goal["target_minutes"] * 60
        # 100%를 넘을 수도 있으므로 min()으로 화면 표시는 100%까지만 제한
        achievement_rate = min(round((today_seconds / target_seconds) * 100), 100)
    else:
        target_seconds = 0
        achievement_rate = 0

    # 12단계: 최근 7일 공부시간 그래프에 사용할 데이터
    weekly_chart_data = get_weekly_chart_data(g.user["id"])
    # 13단계: 이번 달 과목별 공부 비율 도넛 차트에 사용할 데이터
    # 이번 달 기록이 없으면 None이 반환되며, 템플릿에서 안내 문구를 대신 보여준다
    subject_ratio_data = get_subject_ratio_data(g.user["id"])

    # 14단계: 연속 공부일(Streak) 계산
    streak = get_current_streak(g.user["id"])

    return render_template(
        "dashboard/dashboard.html",
        user=g.user,
        subjects=subjects,
        today_seconds=today_seconds,
        week_seconds=week_seconds,
        month_seconds=month_seconds,
        goal=goal,
        target_seconds=target_seconds,
        achievement_rate=achievement_rate,
        weekly_chart_data=weekly_chart_data,
        subject_ratio_data=subject_ratio_data,
        streak=streak,
    )