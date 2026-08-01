import sqlite3
from flask import current_app, g


def get_db():
    """
    현재 요청(request)에서 사용할 DB 연결을 반환하는 함수.
    """
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(e=None):
    """
    요청이 끝났을 때 DB 연결을 닫는 함수.
    """
    db = g.pop("db", None)

    if db is not None:
        db.close()


def _add_column_if_missing(db, table, column_def):
    """
    테이블에 특정 컬럼이 없으면 추가해주는 마이그레이션 헬퍼 함수.
    이미 서비스 중인 DB에 새 기능(컬럼)을 안전하게 추가할 때 사용한다.
    (기존 데이터는 그대로 유지된 채 컬럼만 추가됨)

    Args:
        db: DB 커넥션
        table (str): 테이블 이름
        column_def (str): "컬럼명 타입 [DEFAULT 값]" 형태의 문자열
                           예: "description TEXT DEFAULT ''"
    """
    column_name = column_def.split()[0]
    existing_columns = [
        row["name"] for row in db.execute(f"PRAGMA table_info({table})").fetchall()
    ]

    if column_name not in existing_columns:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column_def}")


def init_db():
    """
    데이터베이스에 필요한 테이블들을 생성하는 함수.
    """
    db = get_db()

    # 사용자(users) 테이블 생성
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            nickname TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 과목(subjects) 테이블 생성
    db.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            color TEXT DEFAULT '#2563eb',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 공부 기록(study_records) 테이블 생성
    db.execute("""
        CREATE TABLE IF NOT EXISTS study_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            start_time TIMESTAMP NOT NULL,
            end_time TIMESTAMP,
            duration_seconds INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (subject_id) REFERENCES subjects (id)
        )
    """)

    # 목표(goals) 테이블 생성
    db.execute("""
        CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            target_minutes INTEGER NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 친구 관계(friendships) 테이블 생성
    db.execute("""
        CREATE TABLE IF NOT EXISTS friendships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            friend_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (friend_id) REFERENCES users (id)
        )
    """)

    # 스터디 그룹(study_groups) 테이블 생성
    # description, is_public, password_hash까지 처음부터 포함 (신규 설치 시 사용)
    db.execute("""
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            invite_code TEXT UNIQUE NOT NULL,
            description TEXT DEFAULT '',
            is_public INTEGER NOT NULL DEFAULT 0,
            password_hash TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (owner_id) REFERENCES users (id)
        )
    """)

    # 그룹 소속(group_members) 테이블 생성
    db.execute("""
        CREATE TABLE IF NOT EXISTS group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES study_groups (id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE (group_id, user_id)
        )
    """)

    # 그룹 채팅 메시지(group_messages) 테이블 생성
    # 그룹 안에서 주고받는 채팅 메시지를 시간 순으로 저장한다.
    # group_id로 "어느 그룹의 채팅인지", user_id로 "누가 보냈는지"를 구분한다.
    db.execute("""
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES study_groups (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 푸시 알림 구독(push_subscriptions) 테이블 생성
    # 브라우저(기기)마다 하나씩 생기는 Web Push 구독 정보를 저장한다.
    # endpoint는 브라우저/기기별로 유일하므로, 한 사용자가 여러 기기(폰+PC 등)에서
    # 구독해도 각각 별도 행으로 저장되어 모두에게 알림을 보낼 수 있다.
    db.execute("""
        CREATE TABLE IF NOT EXISTS push_subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            endpoint TEXT UNIQUE NOT NULL,
            p256dh TEXT NOT NULL,
            auth TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 오후 5시 "공부 안 했으면 알림" 발송 여부를 하루 한 번만 보내기 위해 기록해두는 테이블
    db.execute("""
        CREATE TABLE IF NOT EXISTS daily_reminders_sent (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            reminder_date TEXT NOT NULL,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE (user_id, reminder_date)
        )
    """)

    # ---- 마이그레이션: 이미 만들어져 있던 study_groups 테이블에 새 컬럼 추가 ----
    _add_column_if_missing(db, "study_groups", "description TEXT DEFAULT ''")
    _add_column_if_missing(db, "study_groups", "is_public INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(db, "study_groups", "password_hash TEXT")

    # ---- 마이그레이션: study_records에 "6시간 확인 알림을 마지막으로 언제 보냈는지" 컬럼 추가 ----
    # 이 값이 있어야 스케줄러가 몇 분마다 실행되더라도 6시간마다 딱 한 번씩만 알림을 보낼 수 있다.
    _add_column_if_missing(db, "study_records", "last_checkin_notified_at TIMESTAMP")

    db.commit()


def init_app(app):
    """
    앱 생성 시 db 관련 설정을 등록하는 함수.
    """
    app.teardown_appcontext(close_db)