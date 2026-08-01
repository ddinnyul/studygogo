from models.db import get_db
from models.user import get_user_by_username


def send_friend_request(user_id, target_username):
    """
    아이디(username)로 친구 신청을 보내는 함수.

    Args:
        user_id (int): 신청을 보내는 사용자의 id
        target_username (str): 신청을 받을 사용자의 아이디

    Returns:
        str: 결과를 나타내는 문자열
             "not_found" - 존재하지 않는 아이디
             "self"      - 자기 자신에게 신청
             "exists"    - 이미 친구이거나 신청/수락 상태가 존재함
             "success"   - 신청 성공
    """
    target = get_user_by_username(target_username)

    if target is None:
        return "not_found"

    if target["id"] == user_id:
        return "self"

    db = get_db()

    # 방향에 상관없이 이미 관계가 존재하는지 확인 (중복 신청 방지)
    existing = db.execute(
        """
        SELECT id FROM friendships
        WHERE (user_id = ? AND friend_id = ?)
           OR (user_id = ? AND friend_id = ?)
        """,
        (user_id, target["id"], target["id"], user_id)
    ).fetchone()

    if existing is not None:
        return "exists"

    db.execute(
        "INSERT INTO friendships (user_id, friend_id, status) VALUES (?, ?, 'pending')",
        (user_id, target["id"])
    )
    db.commit()
    return "success"


def get_received_requests(user_id):
    """
    내가 아직 응답하지 않은(대기중인) 친구 요청 목록을 조회하는 함수.
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT f.id AS request_id, u.username, u.nickname
        FROM friendships f
        JOIN users u ON f.user_id = u.id
        WHERE f.friend_id = ? AND f.status = 'pending'
        ORDER BY f.created_at DESC
        """,
        (user_id,)
    ).fetchall()
    return rows


def respond_to_request(request_id, user_id, accept):
    """
    받은 친구 요청에 응답(수락/거절)하는 함수.
    friend_id가 본인인 요청만 처리 가능하게 해서, 남의 요청을 조작하지 못하게 막는다.

    Args:
        request_id (int): friendships 테이블의 id
        user_id (int): 응답하는 사용자(요청을 받은 사람)의 id
        accept (bool): True면 수락, False면 거절(삭제)

    Returns:
        bool: 처리 성공 여부
    """
    db = get_db()
    request_row = db.execute(
        "SELECT * FROM friendships WHERE id = ? AND friend_id = ? AND status = 'pending'",
        (request_id, user_id)
    ).fetchone()

    if request_row is None:
        return False

    if accept:
        db.execute("UPDATE friendships SET status = 'accepted' WHERE id = ?", (request_id,))
    else:
        db.execute("DELETE FROM friendships WHERE id = ?", (request_id,))

    db.commit()
    return True


def get_friends(user_id):
    """
    이미 수락되어 친구가 된 사용자 목록을 조회하는 함수.
    friendships 테이블에는 방향(user_id -> friend_id)이 있지만,
    화면에는 '상대방'만 보여주면 되므로 CASE로 상대방의 id를 골라낸다.
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT u.id AS user_id, u.username, u.nickname
        FROM friendships f
        JOIN users u ON u.id = (
            CASE WHEN f.user_id = ? THEN f.friend_id ELSE f.user_id END
        )
        WHERE (f.user_id = ? OR f.friend_id = ?) AND f.status = 'accepted'
        ORDER BY u.nickname ASC
        """,
        (user_id, user_id, user_id)
    ).fetchall()
    return rows

def is_friend(user_id, other_id):
    """
    두 사용자가 '수락된' 친구 관계인지 확인하는 함수.
    친구 프로필 정보를 볼 수 있는지 권한 체크에 사용한다.
    """
    db = get_db()
    row = db.execute(
        """
        SELECT id FROM friendships
        WHERE status = 'accepted'
          AND ((user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?))
        """,
        (user_id, other_id, other_id, user_id)
    ).fetchone()
    return row is not None