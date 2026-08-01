from models.db import get_db


def send_message(group_id, user_id, message):
    """
    그룹 채팅방에 메시지를 저장하는 함수.

    Args:
        group_id (int): 메시지를 보낼 그룹의 id
        user_id (int): 메시지를 보낸 사용자의 id
        message (str): 메시지 내용

    Returns:
        int: 생성된 메시지의 id
    """
    db = get_db()
    cursor = db.execute(
        "INSERT INTO group_messages (group_id, user_id, message) VALUES (?, ?, ?)",
        (group_id, user_id, message)
    )
    db.commit()
    return cursor.lastrowid


def get_recent_messages(group_id, limit=50):
    """
    그룹 채팅방의 최근 메시지 목록을 '오래된 순'으로 조회하는 함수.
    채팅창은 보통 위(오래된 메시지)에서 아래(최신 메시지)로 표시하므로,
    최신순으로 limit개를 뽑은 뒤 순서를 다시 뒤집는다.

    Args:
        group_id (int): 조회할 그룹의 id
        limit (int): 최대 조회 개수 (기본 50개)

    Returns:
        list[sqlite3.Row]: 메시지 목록 (오래된 메시지가 먼저 나옴)
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT gm.id, gm.message, gm.created_at, gm.user_id, u.nickname
        FROM group_messages gm
        JOIN users u ON u.id = gm.user_id
        WHERE gm.group_id = ?
        ORDER BY gm.id DESC
        LIMIT ?
        """,
        (group_id, limit)
    ).fetchall()
    return list(reversed(rows))


def get_messages_after(group_id, after_id):
    """
    특정 메시지 id 이후에 새로 도착한 메시지만 조회하는 함수.
    채팅 폴링(주기적으로 새 메시지 확인)에 사용한다.

    Args:
        group_id (int): 조회할 그룹의 id
        after_id (int): 이 id보다 큰(= 이후에 생성된) 메시지만 가져옴

    Returns:
        list[sqlite3.Row]: 새로 도착한 메시지 목록 (오래된 순)
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT gm.id, gm.message, gm.created_at, gm.user_id, u.nickname
        FROM group_messages gm
        JOIN users u ON u.id = gm.user_id
        WHERE gm.group_id = ? AND gm.id > ?
        ORDER BY gm.id ASC
        """,
        (group_id, after_id)
    ).fetchall()
    return rows