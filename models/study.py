from models.db import get_db
from datetime import date, timedelta

def get_subjects_by_user(user_id):
    """
    특정 사용자가 등록한 모든 과목 목록을 조회하는 함수.
    최근 등록 순서가 아니라, 이름 순으로 정렬해서 보여준다 (드롭다운에서 찾기 쉽도록).

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        list[sqlite3.Row]: 과목 목록
    """
    db = get_db()
    subjects = db.execute(
        "SELECT * FROM subjects WHERE user_id = ? ORDER BY name ASC",
        (user_id,)
    ).fetchall()
    return subjects


def create_subject(user_id, name):
    """
    새로운 과목을 등록하는 함수.

    Args:
        user_id (int): 과목을 등록하는 사용자의 id
        name (str): 과목 이름

    Returns:
        bool: 등록 성공 여부 (이미 같은 이름의 과목이 있으면 False)
    """
    db = get_db()

    # 같은 사용자가 이미 등록한 과목인지 확인 (중복 방지)
    existing = db.execute(
        "SELECT id FROM subjects WHERE user_id = ? AND name = ?",
        (user_id, name)
    ).fetchone()

    if existing is not None:
        return False

    db.execute(
        "INSERT INTO subjects (user_id, name) VALUES (?, ?)",
        (user_id, name)
    )
    db.commit()
    return True


def get_subject_by_id(subject_id, user_id):
    """
    과목 id로 과목 정보를 조회하는 함수.
    다른 사람의 과목을 조회하지 못하도록 user_id도 함께 확인한다.

    Args:
        subject_id (int): 조회할 과목의 id
        user_id (int): 요청한 사용자의 id (본인 과목인지 확인용)

    Returns:
        sqlite3.Row 또는 None
    """
    db = get_db()
    subject = db.execute(
        "SELECT * FROM subjects WHERE id = ? AND user_id = ?",
        (subject_id, user_id)
    ).fetchone()
    return subject


def delete_subject(subject_id, user_id):
    """
    과목을 삭제하는 함수. 본인의 과목만 삭제 가능하다.

    Args:
        subject_id (int): 삭제할 과목의 id
        user_id (int): 요청한 사용자의 id (본인 확인용)
    """
    db = get_db()
    db.execute(
        "DELETE FROM subjects WHERE id = ? AND user_id = ?",
        (subject_id, user_id)
    )
    db.commit()

from datetime import datetime


def get_ongoing_record(user_id):
    """
    현재 진행 중인 공부 기록이 있는지 조회하는 함수.
    end_time이 NULL인 레코드 = 아직 종료하지 않은, 진행 중인 공부.

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        sqlite3.Row 또는 None: 진행 중인 기록이 있으면 반환, 없으면 None
    """
    db = get_db()
    record = db.execute(
        """
        SELECT sr.*, s.name AS subject_name, s.color AS subject_color
        FROM study_records sr
        JOIN subjects s ON sr.subject_id = s.id
        WHERE sr.user_id = ? AND sr.end_time IS NULL
        """,
        (user_id,)
    ).fetchone()
    return record


def start_study(user_id, subject_id):
    """
    공부를 시작하는 함수. 현재 시각을 start_time으로 저장한다.

    이미 진행 중인 공부가 있으면 중복 시작을 막는다.
    (한 사용자가 동시에 두 과목을 공부할 수는 없으므로)

    Args:
        user_id (int): 공부를 시작하는 사용자의 id
        subject_id (int): 공부할 과목의 id

    Returns:
        int 또는 None: 생성된 기록의 id (이미 진행 중이면 None)
    """
    if get_ongoing_record(user_id) is not None:
        return None

    db = get_db()
    now = datetime.now()

    cursor = db.execute(
        """
        INSERT INTO study_records (user_id, subject_id, start_time)
        VALUES (?, ?, ?)
        """,
        (user_id, subject_id, now)
    )
    db.commit()
    return cursor.lastrowid


def stop_study(user_id):
    """
    진행 중인 공부를 종료하는 함수.
    end_time을 현재 시각으로 기록하고, duration_seconds를 계산해서 저장한다.

    Args:
        user_id (int): 공부를 종료하는 사용자의 id

    Returns:
        int 또는 None: 이번에 공부한 시간(초). 진행 중인 기록이 없으면 None
    """
    record = get_ongoing_record(user_id)

    if record is None:
        return None

    db = get_db()
    now = datetime.now()

    # start_time은 DB에 문자열(TEXT)로 저장되어 있으므로 datetime 객체로 변환
    start_time = datetime.strptime(record["start_time"], "%Y-%m-%d %H:%M:%S.%f")
    duration = int((now - start_time).total_seconds())

    db.execute(
        """
        UPDATE study_records
        SET end_time = ?, duration_seconds = ?
        WHERE id = ?
        """,
        (now, duration, record["id"])
    )
    db.commit()
    return duration

def get_records_by_user(user_id, limit=50):
    """
    특정 사용자의 완료된 공부 기록 목록을 최신순으로 조회하는 함수.
    subjects 테이블과 JOIN해서 과목 이름/색상도 함께 가져온다.

    Args:
        user_id (int): 조회할 사용자의 id
        limit (int): 최대 조회 개수 (기본 50개, 기록이 너무 많아지는 것을 방지)

    Returns:
        list[sqlite3.Row]: 공부 기록 목록 (최신 기록이 먼저 나옴)
    """
    db = get_db()
    records = db.execute(
        """
        SELECT sr.*, s.name AS subject_name, s.color AS subject_color
        FROM study_records sr
        JOIN subjects s ON sr.subject_id = s.id
        WHERE sr.user_id = ? AND sr.end_time IS NOT NULL
        ORDER BY sr.start_time DESC
        LIMIT ?
        """,
        (user_id, limit)
    ).fetchall()
    return records


def get_records_by_user(user_id, limit=50):
    """
    특정 사용자의 완료된 공부 기록 목록을 최신순으로 조회하는 함수.
    subjects 테이블과 JOIN해서 과목 이름/색상도 함께 가져온다.

    Args:
        user_id (int): 조회할 사용자의 id
        limit (int): 최대 조회 개수 (기본 50개, 기록이 너무 많아지는 것을 방지)

    Returns:
        list[sqlite3.Row]: 공부 기록 목록 (최신 기록이 먼저 나옴)
    """
    db = get_db()
    records = db.execute(
        """
        SELECT sr.*, s.name AS subject_name, s.color AS subject_color
        FROM study_records sr
        JOIN subjects s ON sr.subject_id = s.id
        WHERE sr.user_id = ? AND sr.end_time IS NOT NULL
        ORDER BY sr.start_time DESC
        LIMIT ?
        """,
        (user_id, limit)
    ).fetchall()
    return records


def get_records_by_date(user_id, target_date):
    """
    특정 날짜에 해당하는 공부 기록만 조회하는 함수.
    날짜별 필터 조회에 사용한다.

    Args:
        user_id (int): 조회할 사용자의 id
        target_date (str): "YYYY-MM-DD" 형식의 날짜 문자열

    Returns:
        list[sqlite3.Row]: 해당 날짜의 공부 기록 목록
    """
    db = get_db()
    records = db.execute(
        """
        SELECT sr.*, s.name AS subject_name, s.color AS subject_color
        FROM study_records sr
        JOIN subjects s ON sr.subject_id = s.id
        WHERE sr.user_id = ?
          AND sr.end_time IS NOT NULL
          AND DATE(sr.start_time) = ?
        ORDER BY sr.start_time DESC
        """,
        (user_id, target_date)
    ).fetchall()
    return records

def get_total_seconds_today(user_id):
    """
    오늘 하루 동안 공부한 시간의 합계(초)를 조회하는 함수.

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        int: 오늘 공부한 총 시간(초). 기록이 없으면 0
    """
    db = get_db()
    today = date.today().isoformat()  # "YYYY-MM-DD" 형태

    result = db.execute(
        """
        SELECT SUM(duration_seconds) AS total
        FROM study_records
        WHERE user_id = ?
          AND end_time IS NOT NULL
          AND DATE(start_time) = ?
        """,
        (user_id, today)
    ).fetchone()

    # SUM 결과가 없으면(기록이 하나도 없으면) None이 반환되므로 0으로 처리
    return result["total"] or 0


def get_total_seconds_this_week(user_id):
    """
    이번 주(월요일 ~ 오늘) 동안 공부한 시간의 합계(초)를 조회하는 함수.

    Returns:
        int: 이번 주 공부한 총 시간(초)
    """
    db = get_db()
    today = date.today()

    # weekday(): 월요일=0, 화요일=1, ..., 일요일=6
    # 오늘에서 요일 숫자만큼 빼면 이번 주 월요일 날짜가 나온다
    monday = today - timedelta(days=today.weekday())

    result = db.execute(
        """
        SELECT SUM(duration_seconds) AS total
        FROM study_records
        WHERE user_id = ?
          AND end_time IS NOT NULL
          AND DATE(start_time) BETWEEN ? AND ?
        """,
        (user_id, monday.isoformat(), today.isoformat())
    ).fetchone()

    return result["total"] or 0


def get_total_seconds_this_month(user_id):
    """
    이번 달(1일 ~ 오늘) 동안 공부한 시간의 합계(초)를 조회하는 함수.

    Returns:
        int: 이번 달 공부한 총 시간(초)
    """
    db = get_db()
    today = date.today()

    # replace(day=1)로 이번 달 1일 날짜를 만든다
    first_day = today.replace(day=1)

    result = db.execute(
        """
        SELECT SUM(duration_seconds) AS total
        FROM study_records
        WHERE user_id = ?
          AND end_time IS NOT NULL
          AND DATE(start_time) BETWEEN ? AND ?
        """,
        (user_id, first_day.isoformat(), today.isoformat())
    ).fetchone()

    return result["total"] or 0

def get_daily_seconds_last_7_days(user_id):
    """
    최근 7일간(오늘 포함)의 날짜별 공부 시간 합계를 조회하는 함수.
    12단계 주간 그래프에서, 하루하루를 막대로 표시하기 위해 사용한다.

    SQLite의 GROUP BY DATE(start_time)를 이용해 날짜별로 묶어서 합산한다.
    공부를 하지 않은 날짜는 쿼리 결과에 아예 나타나지 않으므로,
    빈 날짜를 0으로 채우는 작업은 utils/analysis.py에서 처리한다.

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        dict: {"YYYY-MM-DD": 초, ...} 형태. 예) {"2026-07-30": 3600, "2026-08-01": 1800}
    """
    db = get_db()
    today = date.today()
    start_day = today - timedelta(days=6)  # 오늘을 포함해 7일 전까지

    rows = db.execute(
        """
        SELECT DATE(start_time) AS study_date, SUM(duration_seconds) AS total
        FROM study_records
        WHERE user_id = ?
          AND end_time IS NOT NULL
          AND DATE(start_time) BETWEEN ? AND ?
        GROUP BY DATE(start_time)
        """,
        (user_id, start_day.isoformat(), today.isoformat())
    ).fetchall()

    # sqlite3.Row 목록을 {"날짜": 초} 형태의 딕셔너리로 변환
    return {row["study_date"]: (row["total"] or 0) for row in rows}

def get_subject_seconds_this_month(user_id):
    """
    이번 달(1일 ~ 오늘) 동안 과목별로 공부한 시간의 합계를 조회하는 함수.
    13단계 '과목별 공부 비율' 도넛 차트에서 사용한다.

    subjects 테이블과 JOIN해서 과목 이름/색상까지 함께 가져오고,
    GROUP BY로 과목별 합계를 낸 뒤, 공부시간이 많은 과목부터 정렬한다.

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        list[sqlite3.Row]: [{name, color, total}, ...] 형태. 이번 달 기록이 있는 과목만 포함됨
    """
    db = get_db()
    today = date.today()
    first_day = today.replace(day=1)

    rows = db.execute(
        """
        SELECT s.name AS name, s.color AS color, SUM(sr.duration_seconds) AS total
        FROM study_records sr
        JOIN subjects s ON sr.subject_id = s.id
        WHERE sr.user_id = ?
          AND sr.end_time IS NOT NULL
          AND DATE(sr.start_time) BETWEEN ? AND ?
        GROUP BY sr.subject_id
        ORDER BY total DESC
        """,
        (user_id, first_day.isoformat(), today.isoformat())
    ).fetchall()

    return rows


def get_current_streak(user_id):
    """
    오늘을 기준으로 며칠 연속 공부했는지(Streak)를 계산하는 함수.
    """
    db = get_db()

    rows = db.execute(
        """
        SELECT DISTINCT DATE(start_time) AS study_date
        FROM study_records
        WHERE user_id = ? AND end_time IS NOT NULL
        """,
        (user_id,)
    ).fetchall()
    study_dates = {row["study_date"] for row in rows}

    if not study_dates:
        return 0

    today = date.today()
    yesterday = today - timedelta(days=1)

    if today.isoformat() in study_dates:
        cursor_date = today
    elif yesterday.isoformat() in study_dates:
        cursor_date = yesterday
    else:
        return 0

    streak = 0
    while cursor_date.isoformat() in study_dates:
        streak += 1
        cursor_date -= timedelta(days=1)

    return streak


def get_studying_status(user_ids):
    """
    여러 사용자의 '현재 공부 중' 여부와 과목명을 한 번에 조회하는 함수.
    친구 목록, 그룹 멤버 목록의 실시간 상태 표시(폴링)에 사용한다.

    한 명씩 조회하면 사람 수만큼 쿼리를 날리게 되므로,
    IN 절로 한 번의 쿼리에서 모두 가져온다.

    Args:
        user_ids (list[int]): 조회할 사용자 id 목록

    Returns:
        dict: {user_id: {"studying": True, "subject_name": "수학", "start_time": "..."}}
              공부 중이 아닌 사용자는 결과에 아예 포함되지 않는다.
    """
    if not user_ids:
        return {}

    db = get_db()
    placeholders = ",".join("?" for _ in user_ids)
    rows = db.execute(
        f"""
        SELECT sr.user_id, sr.start_time, s.name AS subject_name
        FROM study_records sr
        JOIN subjects s ON sr.subject_id = s.id
        WHERE sr.end_time IS NULL AND sr.user_id IN ({placeholders})
        """,
        user_ids
    ).fetchall()

    return {
        row["user_id"]: {
            "studying": True,
            "subject_name": row["subject_name"],
            "start_time": row["start_time"],
        }
        for row in rows
    }

def get_record_by_id(record_id, user_id):
    """
    기록 id로 완료된 공부 기록 하나를 조회하는 함수.
    본인 기록만 조회 가능하다 (다른 사람 기록 열람 방지).
    """
    db = get_db()
    record = db.execute(
        """
        SELECT sr.*, s.name AS subject_name
        FROM study_records sr
        JOIN subjects s ON sr.subject_id = s.id
        WHERE sr.id = ? AND sr.user_id = ? AND sr.end_time IS NOT NULL
        """,
        (record_id, user_id)
    ).fetchone()
    return record


def create_manual_record(user_id, subject_id, start_time, end_time):
    """
    사용자가 시작/종료 시각을 직접 입력해서 공부 기록을 새로 추가하는 함수.
    타이머를 쓰지 않고, 지난 공부를 나중에 기록하고 싶을 때 사용한다.

    Args:
        user_id (int): 기록을 추가하는 사용자의 id
        subject_id (int): 과목 id
        start_time (datetime): 시작 시각
        end_time (datetime): 종료 시각

    Returns:
        str: "invalid_range" - 종료 시각이 시작 시각보다 빠르거나 같음
             "success"        - 추가 성공
    """
    if end_time <= start_time:
        return "invalid_range"

    duration = int((end_time - start_time).total_seconds())

    db = get_db()
    db.execute(
        """
        INSERT INTO study_records (user_id, subject_id, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, subject_id, start_time, end_time, duration)
    )
    db.commit()
    return "success"


def update_record(record_id, user_id, subject_id, start_time, end_time):
    """
    기존 공부 기록의 과목/시작 시각/종료 시각을 수정하는 함수.
    시각이 바뀐 만큼 duration_seconds도 새로 계산해서 함께 저장한다.
    본인 기록만 수정 가능하다.

    Returns:
        str: "not_found"     - 본인 기록이 아니거나 존재하지 않음
             "invalid_range" - 종료 시각이 시작 시각보다 빠르거나 같음
             "success"        - 수정 성공
    """
    db = get_db()

    existing = db.execute(
        "SELECT id FROM study_records WHERE id = ? AND user_id = ?",
        (record_id, user_id)
    ).fetchone()

    if existing is None:
        return "not_found"

    if end_time <= start_time:
        return "invalid_range"

    duration = int((end_time - start_time).total_seconds())

    db.execute(
        """
        UPDATE study_records
        SET subject_id = ?, start_time = ?, end_time = ?, duration_seconds = ?
        WHERE id = ? AND user_id = ?
        """,
        (subject_id, start_time, end_time, duration, record_id, user_id)
    )
    db.commit()
    return "success"


def delete_record(record_id, user_id):
    """
    공부 기록을 삭제하는 함수. 본인 기록만 삭제 가능하다.
    """
    db = get_db()
    db.execute(
        "DELETE FROM study_records WHERE id = ? AND user_id = ?",
        (record_id, user_id)
    )
    db.commit()