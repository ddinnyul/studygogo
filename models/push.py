from models.db import get_db


def save_subscription(user_id, endpoint, p256dh, auth):
    """
    브라우저(기기)로부터 받은 Web Push 구독 정보를 저장하는 함수.

    같은 endpoint(같은 브라우저/기기)로 이미 등록된 구독이 있으면
    user_id를 최신 값으로 덮어쓴다. (같은 브라우저에서 로그아웃 후 다른 계정으로
    로그인해 다시 구독하는 경우를 대비)

    Args:
        user_id (int): 구독을 등록하는 사용자의 id
        endpoint (str): 브라우저가 발급한 push 엔드포인트 URL (기기별로 고유함)
        p256dh (str): 구독 정보에 포함된 공개키(base64)
        auth (str): 구독 정보에 포함된 인증 비밀값(base64)
    """
    db = get_db()
    db.execute(
        """
        INSERT INTO push_subscriptions (user_id, endpoint, p256dh, auth)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(endpoint) DO UPDATE SET
            user_id = excluded.user_id,
            p256dh = excluded.p256dh,
            auth = excluded.auth
        """,
        (user_id, endpoint, p256dh, auth)
    )
    db.commit()


def delete_subscription(endpoint):
    """
    구독을 삭제하는 함수.
    브라우저에서 알림 구독을 취소했거나, 실제 발송 시 만료된(410/404) 구독을
    정리할 때 사용한다.
    """
    db = get_db()
    db.execute("DELETE FROM push_subscriptions WHERE endpoint = ?", (endpoint,))
    db.commit()


def get_subscriptions_by_user(user_id):
    """
    특정 사용자의 모든 구독(여러 기기일 수 있음)을 조회하는 함수.
    """
    db = get_db()
    return db.execute(
        "SELECT * FROM push_subscriptions WHERE user_id = ?",
        (user_id,)
    ).fetchall()


def get_all_user_ids_with_subscription():
    """
    최소 하나 이상의 푸시 구독을 가진 사용자 id 목록을 조회하는 함수.
    오후 5시 알림 대상(공부 기록 없는 사용자)을 거를 때,
    애초에 구독조차 안 한 사용자는 조회할 필요가 없으므로 사용한다.
    """
    db = get_db()
    rows = db.execute(
        "SELECT DISTINCT user_id FROM push_subscriptions"
    ).fetchall()
    return [row["user_id"] for row in rows]
