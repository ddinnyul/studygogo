"""
서버가 항상 켜져 있는 동안 주기적으로 실행되면서,
앱을 켜놓지 않은 사용자에게도 알림을 보내주는 백그라운드 작업(스케줄러).

두 가지 작업을 한다:
1. check_study_checkins   : 공부 타이머가 N시간(기본 6시간) 넘게 켜져 있으면 "아직 계신가요?" 알림
2. check_no_study_reminder: 매일 지정 시각(기본 오후 5시)에, 그날 공부 기록이 하나도 없는 사용자에게
                             "공부는 대체 언제할꺼노?" 알림

주의: 이 스케줄러는 "서버 프로세스가 켜져 있는 동안"에만 동작한다.
      즉, PC를 끄는 게 아니라 '서버(Flask 앱)'가 계속 실행 중이어야 한다.
      배포할 때는 항상 켜져 있는 서버(클라우드 등)에 올려야 이 기능이 의미가 있다.
"""
import logging
from datetime import datetime, date, timedelta

from models.db import get_db
from models.push import get_all_user_ids_with_subscription
from utils.push_sender import send_push_to_user

logger = logging.getLogger(__name__)


def _parse_dt(value):
    """
    DB에 저장된 시각 문자열을 datetime 객체로 변환하는 헬퍼.
    마이크로초가 있을 수도, 없을 수도 있어 두 형식 모두 시도한다.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def check_study_checkins(app):
    """
    진행 중(end_time IS NULL)인 모든 공부 기록을 검사해서,
    설정된 시간(STUDY_CHECKIN_HOURS)이 지날 때마다 "아직 계신가요?" 알림을 보낸다.

    last_checkin_notified_at을 기준으로 삼기 때문에, 이 함수가 몇 분마다
    실행되더라도 같은 기록에 대해 매번 알림이 가지는 않는다.
    """
    with app.app_context():
        db = get_db()
        threshold = timedelta(hours=app.config["STUDY_CHECKIN_HOURS"])
        now = datetime.now()

        records = db.execute(
            "SELECT * FROM study_records WHERE end_time IS NULL"
        ).fetchall()

        for record in records:
            start_time = _parse_dt(record["start_time"])
            if start_time is None:
                continue

            last_notified = _parse_dt(record["last_checkin_notified_at"])
            reference_time = last_notified or start_time

            if now - reference_time < threshold:
                continue

            hours = int(app.config["STUDY_CHECKIN_HOURS"])
            send_push_to_user(
                record["user_id"],
                "아직 공부 중이신가요?",
                f"타이머가 {hours}시간 넘게 켜져 있어요. 계속 공부 중이면 앱을 열어 확인해주세요!",
                url="/dashboard",
            )

            db.execute(
                "UPDATE study_records SET last_checkin_notified_at = ? WHERE id = ?",
                (now, record["id"])
            )

        db.commit()


def check_no_study_reminder(app):
    """
    매일 지정된 시각(NO_STUDY_REMINDER_HOUR)에 한 번 실행되어,
    오늘 공부 기록이 전혀 없는 사용자에게 알림을 보낸다.
    같은 날 중복 발송을 막기 위해 daily_reminders_sent 테이블을 사용한다.
    """
    with app.app_context():
        db = get_db()
        today = date.today().isoformat()

        for user_id in get_all_user_ids_with_subscription():
            already_sent = db.execute(
                "SELECT id FROM daily_reminders_sent WHERE user_id = ? AND reminder_date = ?",
                (user_id, today)
            ).fetchone()
            if already_sent is not None:
                continue

            studied_today = db.execute(
                "SELECT id FROM study_records WHERE user_id = ? AND DATE(start_time) = ?",
                (user_id, today)
            ).fetchone()
            if studied_today is not None:
                continue

            send_push_to_user(
                user_id,
                "공부는 대체 언제할꺼노?",
                "오늘 아직 공부 기록이 없어요. 지금이라도 시작해볼까요?",
                url="/dashboard",
            )

            db.execute(
                "INSERT OR IGNORE INTO daily_reminders_sent (user_id, reminder_date) VALUES (?, ?)",
                (user_id, today)
            )

        db.commit()


def init_scheduler(app):
    """
    앱 생성 시 한 번 호출해서 백그라운드 스케줄러를 등록/시작하는 함수.
    VAPID 키가 설정되지 않았으면(즉, 아직 푸시 기능을 쓸 준비가 안 됐으면)
    스케줄러 자체를 켜지 않는다 (불필요한 작업 방지).
    """
    if not app.config.get("VAPID_PUBLIC_KEY") or not app.config.get("VAPID_PRIVATE_KEY"):
        logger.info("VAPID 키가 설정되지 않아 알림 스케줄러를 시작하지 않습니다.")
        return None

    from apscheduler.schedulers.background import BackgroundScheduler

    scheduler = BackgroundScheduler(timezone="Asia/Seoul")

    # 6시간 확인 알림: 5분마다 대상이 있는지 검사
    scheduler.add_job(
        func=lambda: check_study_checkins(app),
        trigger="interval",
        minutes=5,
        id="study_checkin_job",
        replace_existing=True,
    )

    # 오후 N시 미공부 알림: 매일 정각에 한 번 검사
    scheduler.add_job(
        func=lambda: check_no_study_reminder(app),
        trigger="cron",
        hour=app.config["NO_STUDY_REMINDER_HOUR"],
        minute=0,
        id="no_study_reminder_job",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("알림 스케줄러가 시작되었습니다.")
    return scheduler
