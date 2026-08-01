"""
Web Push(브라우저/OS 푸시 알림) 발송을 담당하는 모듈.

핵심 아이디어:
- 브라우저는 사용자가 "알림 허용"을 누르면 push 구독 정보(endpoint, 공개키 등)를 만들어준다.
- 이 구독 정보를 서버에 저장해두면(models/push.py), 서버는 사용자가 앱을 완전히
  꺼둔 상태에서도 브라우저의 push 서버(Chrome=FCM, Safari=APNs 등)를 통해
  알림을 "대신 전달"해줄 수 있다. 이게 일반 웹사이트가 앱처럼 알림을 보낼 수 있는 원리다.
- 실제 발송은 pywebpush 라이브러리가 처리해준다 (VAPID 서명 포함).
"""
import json
import logging
from flask import current_app

logger = logging.getLogger(__name__)


def _vapid_configured():
    """VAPID 키가 설정되어 있는지 확인. 설정 안 돼있으면 push 기능 자체를 건너뛴다."""
    return bool(
        current_app.config.get("VAPID_PUBLIC_KEY")
        and current_app.config.get("VAPID_PRIVATE_KEY")
    )


def send_push_to_subscription(subscription, title, body, url="/"):
    """
    구독(sqlite3.Row) 하나에 실제 푸시 알림 1건을 발송하는 함수.

    Args:
        subscription: push_subscriptions 테이블의 한 행 (endpoint, p256dh, auth 포함)
        title (str): 알림 제목
        body (str): 알림 본문
        url (str): 알림을 클릭했을 때 이동할 경로

    Returns:
        str: "sent" | "expired" | "skipped" | "error"
             "expired"인 경우 호출하는 쪽에서 DB의 구독을 삭제해줘야 한다
             (더 이상 유효하지 않은 구독이므로 계속 남겨두면 실패만 반복된다).
    """
    if not _vapid_configured():
        logger.warning("VAPID 키가 설정되지 않아 푸시 발송을 건너뜁니다.")
        return "skipped"

    # pywebpush는 무거운 의존성(cryptography 등)을 쓰므로, 실제 발송 시점에만 import한다.
    # (라이브러리가 설치 안 된 환경에서도 나머지 앱 기능은 정상 동작하도록)
    try:
        from pywebpush import webpush, WebPushException
    except ImportError:
        logger.error("pywebpush가 설치되어 있지 않습니다. requirements.txt를 확인하세요.")
        return "skipped"

    subscription_info = {
        "endpoint": subscription["endpoint"],
        "keys": {
            "p256dh": subscription["p256dh"],
            "auth": subscription["auth"],
        },
    }

    payload = json.dumps({
        "title": title,
        "body": body,
        "url": url,
    })

    try:
        webpush(
            subscription_info=subscription_info,
            data=payload,
            vapid_private_key=current_app.config["VAPID_PRIVATE_KEY"],
            vapid_claims={"sub": current_app.config["VAPID_CLAIM_EMAIL"]},
        )
        return "sent"
    except WebPushException as exc:
        status_code = exc.response.status_code if exc.response is not None else None
        # 410 Gone / 404 Not Found = 이 구독은 더 이상 유효하지 않음(브라우저 삭제, 만료 등)
        if status_code in (404, 410):
            logger.info("만료된 구독 발견, 삭제 대상: %s", subscription["endpoint"])
            return "expired"
        logger.error("푸시 발송 실패 (%s): %s", status_code, exc)
        return "error"


def send_push_to_user(user_id, title, body, url="/"):
    """
    특정 사용자의 모든 등록된 기기(구독)로 알림을 발송하는 함수.
    만료된 구독은 자동으로 DB에서 정리한다.

    Returns:
        int: 실제로 발송 성공한 기기 수
    """
    from models.push import get_subscriptions_by_user, delete_subscription

    subscriptions = get_subscriptions_by_user(user_id)
    sent_count = 0

    for sub in subscriptions:
        result = send_push_to_subscription(sub, title, body, url)
        if result == "sent":
            sent_count += 1
        elif result == "expired":
            delete_subscription(sub["endpoint"])

    return sent_count
