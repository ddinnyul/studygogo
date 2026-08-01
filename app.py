import os
from flask import Flask
from config import Config
from routes.main import main_bp
from routes.auth import auth_bp
from routes.study import study_bp
from models import db
from utils.formatters import format_duration
from routes.friend import friend_bp
from routes.group import group_bp
from routes.push import push_bp
from utils.scheduler import init_scheduler

def create_app():
    """
    Flask 애플리케이션을 생성하고 설정하는 함수 (Application Factory 패턴).
    """
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(study_bp)
    app.register_blueprint(friend_bp)
    app.register_blueprint(group_bp)
    app.register_blueprint(push_bp)
    # format_duration 함수를 템플릿(HTML)에서 필터로 쓸 수 있도록 등록
    # 사용 예: {{ record['duration_seconds'] | format_duration }}
    app.jinja_env.filters["format_duration"] = format_duration

    with app.app_context():
        db.init_db()

    # 앱을 꺼도(백그라운드에서도) 알림이 가도록 하는 백그라운드 스케줄러 시작.
    # debug=True일 때 Flask는 코드 변경 감지를 위해 프로세스를 내부적으로 두 번
    # 띄우는데, WERKZEUG_RUN_MAIN 체크로 스케줄러가 중복 실행되는 것을 막는다.
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true" or not app.debug:
        init_scheduler(app)

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("SERVER_PORT") or os.environ.get("PORT") or 5000)
    app.run(host="0.0.0.0", port=port, debug=False)
