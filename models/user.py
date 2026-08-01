from werkzeug.security import generate_password_hash, check_password_hash
from models.db import get_db
from models.study import (
    get_total_seconds_today, get_total_seconds_this_week,
    get_total_seconds_this_month, get_current_streak
)

def create_user(username, password, nickname):
    """
    새로운 사용자를 users 테이블에 저장하는 함수.

    Args:
        username (str): 로그인에 사용할 아이디
        password (str): 사용자가 입력한 원본 비밀번호 (해시 처리 전)
        nickname (str): 화면에 표시될 닉네임

    Returns:
        bool: 가입 성공 여부 (아이디 중복이면 False)
    """
    db = get_db()

    # 비밀번호를 해시로 변환 (원본 비밀번호는 저장하지 않음)
    password_hash = generate_password_hash(password)

    try:
        db.execute(
            "INSERT INTO users (username, password_hash, nickname) VALUES (?, ?, ?)",
            (username, password_hash, nickname),
        )
        db.commit()
        return True
    except db.IntegrityError:
        # username에 UNIQUE 제약이 걸려있으므로,
        # 이미 존재하는 아이디로 가입 시도하면 이 예외가 발생한다
        return False


def get_user_by_username(username):
    """
    아이디(username)로 사용자 정보를 조회하는 함수.
    로그인, 중복 확인 등에서 공통으로 사용한다.

    Returns:
        sqlite3.Row 또는 None: 사용자가 없으면 None 반환
    """
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    return user


def verify_password(username, password):
    """
    로그인 시 아이디/비밀번호가 올바른지 확인하는 함수.

    Returns:
        sqlite3.Row 또는 None: 인증 성공 시 사용자 정보, 실패 시 None
    """
    user = get_user_by_username(username)

    if user is None:
        return None

    # 입력한 비밀번호를 해시로 변환해 DB에 저장된 해시와 비교
    if check_password_hash(user["password_hash"], password):
        return user

    return None

def get_user_by_id(user_id):
    """
    사용자 고유 번호(id)로 사용자 정보를 조회하는 함수.
    로그인 상태 확인(session) 시 사용한다.
    """
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    return user

def get_user_stats(user_id):
    """
    특정 사용자의 프로필 통계(오늘/주간/월간 공부시간, 연속 공부일)를 조회하는 함수.
    '친구 정보 보기', '그룹 멤버 정보 보기'에서 공통으로 사용한다.

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        dict 또는 None: 사용자가 없으면 None
    """
    user = get_user_by_id(user_id)

    if user is None:
        return None

    return {
        "user_id": user["id"],
        "nickname": user["nickname"],
        "username": user["username"],
        "today_seconds": get_total_seconds_today(user_id),
        "week_seconds": get_total_seconds_this_week(user_id),
        "month_seconds": get_total_seconds_this_month(user_id),
        "streak": get_current_streak(user_id),
    }