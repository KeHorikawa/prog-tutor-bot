"""入口のパスワードとニックネームの確認。"""

import hmac
import unicodedata

TEACHER = "teacher"
STUDENT = "student"

ROLE_LABELS = {TEACHER: "👩‍🏫 先生", STUDENT: "🧒 生徒"}


def check_password(entered: str, teacher_password: str, student_password: str) -> str | None:
    """パスワードが合っていれば役割("teacher" / "student")を、違えば None を返す。"""
    entered = entered.strip().encode()
    # 時間差から推測されにくい比べ方をする
    if hmac.compare_digest(entered, teacher_password.encode()):
        return TEACHER
    if hmac.compare_digest(entered, student_password.encode()):
        return STUDENT
    return None


def validate_nickname(raw: str, max_chars: int) -> tuple[str | None, str | None]:
    """ニックネームを整えて確かめる。(整えたニックネーム, エラーメッセージ) を返す。"""
    nickname = unicodedata.normalize("NFKC", raw).strip()
    if not nickname:
        return None, "ニックネームを入れてね。"
    if len(nickname) > max_chars:
        return None, f"ニックネームは {max_chars} 文字までにしてね。"
    if any(unicodedata.category(c).startswith("C") for c in nickname):
        return None, "ニックネームに使えない文字が入ってるで。"
    return nickname, None
