"""会話ログ(ローカルのみ)。

logs/YYYY-MM-DD.jsonl に、1行に1つの出来事を JSON で追記する(日付は日本時間)。

出来事の種類(event):
- "turn"      : 子どもの送信(質問 / まだわからない)と、bot の返事の1往復
- "feedback"  : ボタンでの評価。どの返事への評価かは turn_id でわかる
                (wakatta = わかった!、mada = まだわからない、new_topic = べつの質問)
- "api_error" : bot の呼び出しに失敗した

どの行にも共通で入る項目:
- ts              : 時刻(日本時間、ISO 形式)
- session_id      : 入口から入ってから「おわる」までのID
- conversation_id : 「さいしょからやりなおす」までのID
- nickname, role  : ニックネーム、teacher / student
"""

import json
import logging
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")
_write_lock = threading.Lock()  # 何人かが同時に使っても、行がまざらないように

_log = logging.getLogger(__name__)


class ConversationLogger:
    """ログをファイルに書く。enabled=False(Cloud)のときは何もしない。"""

    def __init__(self, log_dir: Path, enabled: bool):
        self.log_dir = log_dir
        self.enabled = enabled

    def _write(self, record: dict) -> None:
        if not self.enabled:
            return
        now = datetime.now(JST)
        record = {"ts": now.isoformat(timespec="seconds"), **record}
        path = self.log_dir / f"{now.date().isoformat()}.jsonl"
        try:
            with _write_lock:
                self.log_dir.mkdir(parents=True, exist_ok=True)
                with path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            # ログが書けなくても、子どもの画面は止めない
            _log.exception("会話ログを書けませんでした: %s", path)

    def turn(self, common: dict, *, turn_id: str, kind: str, question: str, code: str, error: str,
             editor: str, hint_level: int, reply: str, model: str, latency_ms: int) -> None:
        self._write({
            "event": "turn", **common, "turn_id": turn_id, "kind": kind,
            "editor": editor, "hint_level": hint_level,
            "question": question, "code": code, "error": error,
            "reply": reply, "model": model, "latency_ms": latency_ms,
        })

    def feedback(self, common: dict, *, turn_id: str | None, feedback: str, hint_level: int) -> None:
        self._write({
            "event": "feedback", **common, "turn_id": turn_id,
            "feedback": feedback, "hint_level": hint_level,
        })

    def api_error(self, common: dict, *, kind: str, error_type: str, hint_level: int) -> None:
        self._write({
            "event": "api_error", **common, "kind": kind,
            "error_type": error_type, "hint_level": hint_level,
        })
