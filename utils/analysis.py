"""
공부 데이터를 '분석'해서 화면에 보여주기 좋은 형태로 가공하는 모듈.

models/ 폴더가 DB에서 데이터를 '가져오는' 역할이라면,
utils/analysis.py는 가져온 데이터를 그래프/통계용으로 '가공'하는 역할을 맡는다.
(예: 빈 날짜를 0으로 채우기, 초 단위를 분 단위로 바꾸기, 요일 라벨 붙이기 등)
"""

from datetime import date, timedelta
from models.study import get_daily_seconds_last_7_days, get_subject_seconds_this_month

# 파이썬 date.weekday()는 월요일=0 ~ 일요일=6 을 반환하므로,
# 인덱스에 맞춰 한글 요일 이름을 미리 정의해둔다.
WEEKDAY_NAMES = ["월", "화", "수", "목", "금", "토", "일"]


def get_weekly_chart_data(user_id):
    """
    최근 7일간의 공부 시간을 막대그래프(Chart.js)에 바로 사용할 수 있는
    형태로 가공하는 함수.

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        dict: {
            "labels": ["7/27(월)", "7/28(화)", ..., "8/2(일)"],  # 그래프 x축 라벨
            "minutes": [30, 0, 45, 0, 60, 0, 20]                 # 각 날짜별 공부 시간(분)
        }
    """
    # {"YYYY-MM-DD": 초} 형태의 딕셔너리로 실제 기록을 가져온다
    daily_seconds = get_daily_seconds_last_7_days(user_id)

    today = date.today()
    labels = []
    minutes = []

    # range(6, -1, -1) -> 6, 5, 4, ..., 1, 0
    # "6일 전"부터 "0일 전(오늘)"까지 순서대로 훑으면서 날짜를 하루씩 채운다
    for days_ago in range(6, -1, -1):
        target_date = today - timedelta(days=days_ago)
        date_str = target_date.isoformat()

        weekday_label = WEEKDAY_NAMES[target_date.weekday()]
        labels.append(f"{target_date.month}/{target_date.day}({weekday_label})")

        # 기록이 없는 날짜는 .get()의 기본값 0이 사용된다
        seconds = daily_seconds.get(date_str, 0)
        minutes.append(round(seconds / 60))  # 초 -> 분

    return {"labels": labels, "minutes": minutes}

def get_subject_ratio_data(user_id):
    """
    이번 달 과목별 공부 비율을 도넛 차트(Chart.js)에 바로 사용할 수 있는
    형태로 가공하는 함수.

    각 과목이 이번 달 전체 공부 시간에서 몇 %를 차지하는지 계산하고,
    subjects 테이블에 저장된 과목별 색상을 그대로 함께 넘겨준다
    (그래야 '과목 관리' 페이지에서 보던 색과 그래프 색이 항상 일치한다).

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        dict 또는 None: {
            "labels": ["수학", "영어", "국어"],
            "minutes": [120, 90, 30],
            "percentages": [50.0, 37.5, 12.5],
            "colors": ["#2563eb", "#f97316", "#16a34a"]
        }
        이번 달 기록이 하나도 없으면 None을 반환한다 (차트를 그릴 데이터가 없으므로).
    """
    subject_rows = get_subject_seconds_this_month(user_id)

    # 이번 달에 공부한 기록이 아예 없는 경우 -> 차트 대신 안내 문구를 보여줘야 하므로 None 반환
    if not subject_rows:
        return None

    total_seconds = sum(row["total"] for row in subject_rows)

    labels = []
    minutes = []
    percentages = []
    colors = []

    for row in subject_rows:
        labels.append(row["name"])
        minutes.append(round(row["total"] / 60))
        # 소수점 첫째 자리까지 비율(%) 계산
        percentages.append(round(row["total"] / total_seconds * 100, 1))
        colors.append(row["color"])

    return {
        "labels": labels,
        "minutes": minutes,
        "percentages": percentages,
        "colors": colors,
    }