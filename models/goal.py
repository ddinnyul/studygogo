from models.db import get_db


def get_goal(user_id):
    """
    사용자의 하루 목표 공부 시간을 조회하는 함수.

    Args:
        user_id (int): 조회할 사용자의 id

    Returns:
        sqlite3.Row 또는 None: 목표가 설정되어 있지 않으면 None
    """
    db = get_db()
    goal = db.execute(
        "SELECT * FROM goals WHERE user_id = ?", (user_id,)
    ).fetchone()
    return goal


def set_goal(user_id, target_minutes):
    """
    사용자의 하루 목표 공부 시간을 설정(또는 수정)하는 함수.
    이미 목표가 있으면 값을 덮어쓰고(UPDATE), 없으면 새로 만든다(INSERT).
    이런 패턴을 'UPSERT'라고 부른다.

    Args:
        user_id (int): 목표를 설정할 사용자의 id
        target_minutes (int): 하루 목표 공부 시간(분)
    """
    db = get_db()

    if get_goal(user_id) is not None:
        db.execute(
            "UPDATE goals SET target_minutes = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
            (target_minutes, user_id)
        )
    else:
        db.execute(
            "INSERT INTO goals (user_id, target_minutes) VALUES (?, ?)",
            (user_id, target_minutes)
        )

    db.commit()