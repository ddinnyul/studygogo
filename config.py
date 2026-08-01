import os

# 프로젝트의 기본 경로(BASE_DIR)를 구함
# __file__은 현재 파일(config.py)의 경로를 의미
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """
    Flask 애플리케이션의 설정 값을 모아두는 클래스.
    app.py에서 app.config.from_object(Config)로 불러와 사용한다.
    """

    # 세션(로그인 유지)을 암호화하는 데 사용되는 비밀 키
    # 실제 서비스에서는 절대 코드에 노출하지 않고 환경변수로 관리해야 하지만,
    # 지금은 학습용 프로젝트이므로 간단하게 문자열로 지정한다.
    SECRET_KEY = os.environ.get("SECRET_KEY", "junganggoa-secret-key")

    # SQLite 데이터베이스 파일의 경로를 지정
    # instance 폴더 안에 junganggoa.db 파일을 생성/사용하겠다는 의미
    DATABASE = os.path.join(BASE_DIR, "instance", "JungAngGoa.db")

    # ---- Web Push(브라우저 푸시 알림) 관련 설정 ----
    # VAPID 키 쌍은 "이 서버가 보낸 알림이 맞다"는 것을 브라우저 푸시 서버에
    # 증명하는 용도로 쓰인다. generate_vapid_keys.py를 한 번 실행해서 나온
    # 값을 환경변수(VAPID_PUBLIC_KEY / VAPID_PRIVATE_KEY)로 등록해야 한다.
    # (키가 없으면 push 관련 기능은 자동으로 비활성화되고, 나머지 기능은 정상 동작한다.)
    VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
    VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")

    # 푸시 발송 시 상대 푸시 서버(Google/Mozilla 등)에 "문제 생기면 여기로 연락달라"고
    # 알려주는 연락처. 본인 이메일로 바꿔서 사용해도 되고, 그대로 둬도 동작한다.
    VAPID_CLAIM_EMAIL = os.environ.get("VAPID_CLAIM_EMAIL", "mailto:admin@example.com")

    # 오후 몇 시에 "오늘 공부 안 했으면" 알림을 보낼지 (24시간 기준, 정각)
    NO_STUDY_REMINDER_HOUR = int(os.environ.get("NO_STUDY_REMINDER_HOUR", "17"))

    # 진행 중인 공부가 몇 시간 지나면 "아직 계신가요?" 확인 알림을 보낼지
    STUDY_CHECKIN_HOURS = float(os.environ.get("STUDY_CHECKIN_HOURS", "6"))