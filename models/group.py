import secrets
import string
from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash
from models.db import get_db


def _generate_invite_code(db, length=6):
    """
    중복되지 않는 초대 코드를 생성하는 내부 함수.
    """
    alphabet = string.ascii_uppercase + string.digits

    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(length))
        existing = db.execute(
            "SELECT id FROM study_groups WHERE invite_code = ?", (code,)
        ).fetchone()
        if existing is None:
            return code


def create_group(user_id, name, description="", is_public=False, password=""):
    """
    새로운 스터디 그룹을 만드는 함수.

    Args:
        user_id (int): 그룹을 만드는 사용자(방장)의 id
        name (str): 그룹 이름
        description (str): 그룹 설명
        is_public (bool): True면 '공개 그룹 둘러보기' 목록에 노출됨
        password (str): 참여 시 필요한 비밀번호. 빈 문자열이면 비밀번호 없음

    Returns:
        int: 생성된 그룹의 id
    """
    db = get_db()
    invite_code = _generate_invite_code(db)

    # 비밀번호를 설정했을 때만 해시로 변환해서 저장 (평문 저장 금지)
    password_hash = generate_password_hash(password) if password else None

    cursor = db.execute(
        """
        INSERT INTO study_groups (name, owner_id, invite_code, description, is_public, password_hash)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (name, user_id, invite_code, description, 1 if is_public else 0, password_hash)
    )
    group_id = cursor.lastrowid

    # 방장을 group_members에도 등록
    db.execute(
        "INSERT INTO group_members (group_id, user_id) VALUES (?, ?)",
        (group_id, user_id)
    )
    db.commit()
    return group_id


def _check_group_password(group, password):
    """
    그룹에 비밀번호가 설정되어 있는 경우, 입력한 비밀번호가 맞는지 확인하는 내부 함수.
    비밀번호가 설정되어 있지 않으면 항상 통과.
    """
    if group["password_hash"] is None:
        return True
    return check_password_hash(group["password_hash"], password or "")


def join_group_by_code(user_id, invite_code, password=""):
    """
    초대 코드로 스터디 그룹에 참여하는 함수.

    Returns:
        str: "not_found" / "already_member" / "wrong_password" / "success"
    """
    db = get_db()
    group = db.execute(
        "SELECT * FROM study_groups WHERE invite_code = ?", (invite_code.strip().upper(),)
    ).fetchone()

    if group is None:
        return "not_found"

    return _join_common(db, group, user_id, password)


def join_group_by_id(user_id, group_id, password=""):
    """
    '공개 그룹 둘러보기' 목록에서 그룹 id로 바로 참여하는 함수.

    Returns:
        str: "not_found" / "already_member" / "wrong_password" / "success"
    """
    db = get_db()
    group = db.execute(
        "SELECT * FROM study_groups WHERE id = ? AND is_public = 1", (group_id,)
    ).fetchone()

    if group is None:
        return "not_found"

    return _join_common(db, group, user_id, password)


def _join_common(db, group, user_id, password):
    """
    join_group_by_code / join_group_by_id가 공통으로 사용하는 가입 처리 로직.
    """
    already = db.execute(
        "SELECT id FROM group_members WHERE group_id = ? AND user_id = ?",
        (group["id"], user_id)
    ).fetchone()

    if already is not None:
        return "already_member"

    if not _check_group_password(group, password):
        return "wrong_password"

    db.execute(
        "INSERT INTO group_members (group_id, user_id) VALUES (?, ?)",
        (group["id"], user_id)
    )
    db.commit()
    return "success"


def get_groups_by_user(user_id):
    """
    사용자가 속한 스터디 그룹 목록을 조회하는 함수.
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT g.id, g.name, g.description, g.invite_code, g.owner_id, g.is_public,
               (g.password_hash IS NOT NULL) AS has_password,
               (SELECT COUNT(*) FROM group_members WHERE group_id = g.id) AS member_count
        FROM study_groups g
        JOIN group_members gm ON gm.group_id = g.id
        WHERE gm.user_id = ?
        ORDER BY g.created_at DESC
        """,
        (user_id,)
    ).fetchall()
    return rows


def get_public_groups(user_id):
    """
    공개 그룹 중, 내가 아직 가입하지 않은 그룹 목록을 조회하는 함수.
    '공개 그룹 둘러보기' 섹션에서 사용한다.
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT g.id, g.name, g.description, g.invite_code,
               (g.password_hash IS NOT NULL) AS has_password,
               (SELECT COUNT(*) FROM group_members WHERE group_id = g.id) AS member_count
        FROM study_groups g
        WHERE g.is_public = 1
          AND g.id NOT IN (SELECT group_id FROM group_members WHERE user_id = ?)
        ORDER BY g.created_at DESC
        """,
        (user_id,)
    ).fetchall()
    return rows


def get_group_if_member(group_id, user_id):
    """
    사용자가 실제로 속한 그룹인지 확인하고, 맞다면 그룹 정보를 반환하는 함수.
    """
    db = get_db()
    group = db.execute(
        """
        SELECT g.* FROM study_groups g
        JOIN group_members gm ON gm.group_id = g.id
        WHERE g.id = ? AND gm.user_id = ?
        """,
        (group_id, user_id)
    ).fetchone()
    return group


def get_group_members_with_today_seconds(group_id):
    """
    그룹 멤버 목록과, 각 멤버의 '오늘' 공부 시간(초)을 함께 조회하는 함수.
    """
    db = get_db()
    today = date.today().isoformat()

    rows = db.execute(
        """
        SELECT
            u.id AS user_id,
            u.nickname AS nickname,
            COALESCE(SUM(
                CASE
                    WHEN sr.end_time IS NOT NULL AND DATE(sr.start_time) = ?
                    THEN sr.duration_seconds
                    ELSE 0
                END
            ), 0) AS today_seconds
        FROM group_members gm
        JOIN users u ON u.id = gm.user_id
        LEFT JOIN study_records sr ON sr.user_id = u.id
        WHERE gm.group_id = ?
        GROUP BY u.id
        ORDER BY today_seconds DESC
        """,
        (today, group_id)
    ).fetchall()
    return rows


def delete_group(group_id, user_id):
    """
    스터디 그룹을 삭제하는 함수. 방장(owner)만 삭제할 수 있다.

    Args:
        group_id (int): 삭제할 그룹의 id
        user_id (int): 요청한 사용자의 id (방장 확인용)

    Returns:
        bool: 삭제 성공 여부 (방장이 아니면 False)
    """
    db = get_db()

    group = db.execute(
        "SELECT * FROM study_groups WHERE id = ? AND owner_id = ?",
        (group_id, user_id)
    ).fetchone()

    if group is None:
        # 그룹이 없거나, 요청한 사람이 방장이 아님
        return False

    # group_members를 먼저 지우고 (외래키 참조 때문에), 그다음 study_groups를 지운다
    db.execute("DELETE FROM group_members WHERE group_id = ?", (group_id,))
    db.execute("DELETE FROM study_groups WHERE id = ?", (group_id,))
    db.commit()
    return True

def remove_member(group_id, owner_id, target_user_id):
    """
    그룹에서 특정 멤버를 추방하는 함수. 방장(owner)만 추방할 수 있다.

    Args:
        group_id (int): 대상 그룹의 id
        owner_id (int): 요청한 사용자의 id (방장인지 확인용)
        target_user_id (int): 추방할 멤버의 id

    Returns:
        str: "not_owner"    - 요청자가 방장이 아님
             "cannot_kick_self" - 방장 자기 자신은 추방 불가
             "not_member"    - 대상이 그룹 멤버가 아님
             "success"       - 추방 성공
    """
    db = get_db()

    group = db.execute(
        "SELECT * FROM study_groups WHERE id = ?", (group_id,)
    ).fetchone()

    if group is None or group["owner_id"] != owner_id:
        return "not_owner"

    if target_user_id == owner_id:
        return "cannot_kick_self"

    member = db.execute(
        "SELECT id FROM group_members WHERE group_id = ? AND user_id = ?",
        (group_id, target_user_id)
    ).fetchone()

    if member is None:
        return "not_member"

    db.execute(
        "DELETE FROM group_members WHERE group_id = ? AND user_id = ?",
        (group_id, target_user_id)
    )
    db.commit()
    return "success"

def shares_group(user_id, other_id):
    """
    두 사용자가 하나 이상의 같은 스터디 그룹에 속해 있는지 확인하는 함수.
    그룹 멤버의 프로필 정보를 볼 수 있는지 권한 체크에 사용한다.
    """
    db = get_db()
    row = db.execute(
        """
        SELECT gm1.group_id
        FROM group_members gm1
        JOIN group_members gm2 ON gm1.group_id = gm2.group_id
        WHERE gm1.user_id = ? AND gm2.user_id = ?
        LIMIT 1
        """,
        (user_id, other_id)
    ).fetchone()
    return row is not None