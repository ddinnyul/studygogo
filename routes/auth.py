from functools import wraps
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, session, g
)
from models.user import create_user, get_user_by_username, verify_password, get_user_by_id
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    회원가입 페이지를 보여주고(GET), 회원가입을 처리하는(POST) 함수.
    """
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        password_check = request.form.get("password_check", "")
        nickname = request.form.get("nickname", "").strip()

        error = None

        if not username or not password or not nickname:
            error = "모든 항목을 입력해주세요."
        elif len(password) < 4:
            error = "비밀번호는 4자 이상이어야 합니다."
        elif password != password_check:
            error = "비밀번호가 일치하지 않습니다."
        elif get_user_by_username(username) is not None:
            error = "이미 사용 중인 아이디입니다."

        if error:
            flash(error, "danger")
            return render_template("auth/register.html")

        create_user(username, password, nickname)
        flash("회원가입이 완료되었습니다! 로그인해주세요.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    로그인 페이지를 보여주고(GET), 로그인을 처리하는(POST) 함수.
    로그인에 성공하면 session에 user_id를 저장해 로그인 상태를 유지한다.
    """
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = verify_password(username, password)

        if user is None:
            flash("아이디 또는 비밀번호가 올바르지 않습니다.", "danger")
            return render_template("auth/login.html")

        # 로그인 성공: session에 사용자 id를 저장
        # session은 서버가 SECRET_KEY로 암호화해서 쿠키에 저장하므로 사용자가 조작할 수 없다
        session.clear()
        session["user_id"] = user["id"]

        flash(f"{user['nickname']}님, 환영합니다!", "success")
        return redirect(url_for("main.index"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    """
    로그아웃 처리 함수.
    session을 비워서 로그인 상태를 해제한다.
    """
    session.clear()
    flash("로그아웃되었습니다.", "success")
    return redirect(url_for("main.index"))


@auth_bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")

    if user_id is None:
        g.user = None
    else:
        g.user = get_user_by_id(user_id)


def get_user_by_username_by_id(user_id):
    """
    user_id로 사용자 정보를 조회하는 헬퍼 함수.
    models/user.py에 있는 함수만으로는 id 조회가 안 되므로 여기서 처리한다.
    (다음 단계 정리 시 models/user.py로 옮길 수도 있음)
    """
    from models.db import get_db
    db = get_db()
    return db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def login_required(view):
    """
    로그인이 필요한 페이지에 붙이는 데코레이터.
    로그인하지 않은 사용자가 접근하면 로그인 페이지로 강제 이동시킨다.

    사용 예:
        @login_required
        def dashboard():
            ...
    """
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("로그인이 필요한 페이지입니다.", "danger")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped_view