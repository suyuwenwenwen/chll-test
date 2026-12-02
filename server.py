#!/usr/bin/env python3
"""CHLL Chinese character E-writing diagnosis system — Backend v2.

Loads questions from data/questions/<type>/questions.json directories.
Serves static files and API endpoints.
Pure stdlib: http.server + sqlite3 + json.
"""

import hashlib
import io
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from openpyxl import Workbook

ROOT = os.path.dirname(os.path.abspath(__file__))
# 数据目录可用环境变量覆盖：云端部署时指向持久磁盘（如 DATA_DIR=/data），防止重启丢数据
DATA_DIR = os.environ.get("DATA_DIR", ROOT)
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "data.db")
STATIC_DIR = os.path.join(ROOT, "static")
QUESTIONS_DIR = os.path.join(ROOT, "data", "questions")
EXPORTS_DIR = os.path.join(DATA_DIR, "exports")
PORT = int(os.environ.get("PORT", "5000"))

# ── Accounts: 邀请码即账号（无密码、无注册） ──────────────
SESSION_COOKIE = "chll_token"
SESSION_TTL_SECONDS = 90 * 24 * 3600      # 登录态保留 90 天
INVITE_CODE_MIN = 3                       # 邀请码长度范围（可自定义，如 S001 / CHEN01）
INVITE_CODE_MAX = 16
LOGIN_FAIL_WINDOW = 600                   # 限流窗口：10 分钟
LOGIN_FAIL_LIMIT = 10                     # 窗口内最多失败 10 次

# 每个请求的上下文（IP / scheme / Cookie），由 Handler 或 wsgi 入口写入
_request_state = threading.local()
_login_failures = {}                      # ip -> (count, window_start)

# ── Question sets (by HSK level, in presentation order) ──
# 两套题库：hsk12（学习中文6个月~1年）、hsk34（学习中文1.5~2年）。
# 作文题 (essay) 每级 2 道，共用同一个 5 话题选题池：被试一次选 2 个话题，先写第 1 个再写第 2 个。
QUESTION_SETS = {
    "hsk12": [
        ("selection_radical",    "T1 形旁辨析"),
        ("pinyin_input",         "T2 拼音输入"),
        ("selection_phonetic",   "T3 模糊音判断"),
        ("selection_context",    "T4 语境选词"),
        ("selection_graphic",    "T5 形近字辨识"),
        ("essay",                "T6 作文（选题池）"),
    ],
    "hsk34": [
        ("selection_radical",    "T1 形旁辨析"),
        ("pinyin_input",         "T2 拼音输入"),
        ("selection_phonetic",   "T3 模糊音判断"),
        ("selection_context",    "T4 语境选词"),
        ("selection_graphic",    "T5 形近字辨识"),
        ("essay",                "T6 作文（选题池）"),
    ],
}

LEVEL_LABELS = {
    "hsk12": "HSK1-2 级（学习中文6个月~1年）",
    "hsk34": "HSK3-4 级（学习中文1.5~2年）",
}


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    schema = os.path.join(ROOT, "schema.sql")
    with open(schema, "r", encoding="utf-8") as f:
        sqlite3.connect(DB_PATH).executescript(f.read())


def migrate_schema():
    """为旧数据库补齐新增列（幂等）。老数据保留，不清除。"""
    db = get_db()
    cols_q = {r["name"] for r in db.execute("PRAGMA table_info(questions)").fetchall()}
    cols_e = {r["name"] for r in db.execute("PRAGMA table_info(experiment_data)").fetchall()}
    if "level" not in cols_q:
        db.execute("ALTER TABLE questions ADD COLUMN level TEXT NOT NULL DEFAULT 'legacy'")
        print("[db] Added questions.level column")
    if "test_level" not in cols_e:
        db.execute("ALTER TABLE experiment_data ADD COLUMN test_level TEXT NOT NULL DEFAULT ''")
        print("[db] Added experiment_data.test_level column")
    db.commit()
    db.close()


# ---------------------------------------------------------------------------
# Question loading from JSON directories
# ---------------------------------------------------------------------------

def prepare_question_for_runtime(question):
    """Normalize question data for a fixed-order standardized test."""
    qtype = question.get("question_type", "")
    if qtype in {"selection_radical", "selection_phonetic", "selection_context", "selection_graphic"}:
        options = question.get("options")
        if isinstance(options, list) and len(options) > 1:
            question_id = str(question.get("id", ""))
            seed = sum(ord(ch) for ch in question_id)
            shuffled = list(options)
            for index in range(len(shuffled) - 1, 0, -1):
                swap_idx = (seed + index) % (index + 1)
                shuffled[index], shuffled[swap_idx] = shuffled[swap_idx], shuffled[index]

            labels = ["A", "B", "C", "D"]
            for idx, option in enumerate(shuffled):
                option_copy = dict(option)
                option_copy["label"] = labels[idx]
                shuffled[idx] = option_copy

            question["options"] = shuffled

    return question


def load_questions_from_disk():
    """Load all questions from data/questions/<level>/<type>/questions.json files."""
    questions = []
    for level, type_list in QUESTION_SETS.items():
        order_base = 0
        for qtype, _label in type_list:
            qfile = os.path.join(QUESTIONS_DIR, level, qtype, "questions.json")
            if not os.path.isfile(qfile):
                print(f"[warn] Missing question file: {qfile}")
                continue

            with open(qfile, "r", encoding="utf-8") as f:
                items = json.load(f)

            for i, item in enumerate(items):
                item = dict(item)
                item["question_type"] = qtype
                item["level"] = level
                item["order_idx"] = order_base + i
                item = prepare_question_for_runtime(item)
                questions.append(item)

            order_base += len(items)
            print(f"[db] Loaded {len(items)} {_label} questions from {level}/{qtype}/")

    return questions


def sync_questions_to_db():
    """把磁盘题库同步到数据库（UPSERT）。

    按 (level, order_idx) 匹配：已存在的题目 UPDATE 内容（id 保持不变，
    experiment_data 的 question_id 引用不破）；新题目 INSERT。
    旧题库（level='legacy'）保留不动；绝不清空已收集的 experiment_data。
    服务器每次重启/重部署都会调用本函数，因此改题库后 pull + Reload 即自动生效。
    """
    db = get_db()
    questions = load_questions_from_disk()

    if not questions:
        print("[warn] No questions found on disk")
        db.close()
        return

    # 已存在的 (level, order_idx) -> id（legacy 旧题不参与同步）
    existing = {
        (r["level"], r["order_idx"]): r["id"]
        for r in db.execute(
            "SELECT id, level, order_idx FROM questions WHERE level != 'legacy'"
        ).fetchall()
    }

    data_keys = [
        "options", "show_pinyin", "stimulus_pinyin", "phonetic_trap",
        "stimulus_i18n",
        "images", "topics",
    ]

    updated = 0
    inserted = 0
    for q in questions:
        key = (q["level"], q.get("order_idx", 0))

        # Extract type-specific data
        data_json = {}
        for dk in data_keys:
            if dk in q:
                data_json[dk] = q[dk]

        prompt = json.dumps(q.get("prompt_i18n", {}), ensure_ascii=False)
        data = json.dumps(data_json, ensure_ascii=False)

        if key in existing:
            db.execute(
                """UPDATE questions
                   SET question_type = ?, target_word = ?, stimulus_context = ?,
                       prompt_i18n = ?, data_json = ?, order_idx = ?
                   WHERE id = ?""",
                (
                    q["question_type"],
                    q.get("target_word", ""),
                    q.get("stimulus_context", ""),
                    prompt,
                    data,
                    q.get("order_idx", 0),
                    existing[key],
                ),
            )
            updated += 1
        else:
            db.execute(
                """INSERT INTO questions
                   (question_type, target_word, stimulus_context,
                    prompt_i18n, data_json, order_idx, level)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    q["question_type"],
                    q.get("target_word", ""),
                    q.get("stimulus_context", ""),
                    prompt,
                    data,
                    q.get("order_idx", 0),
                    q["level"],
                ),
            )
            inserted += 1

    db.commit()
    db.close()
    print(f"[db] Synced questions: {updated} updated, {inserted} inserted (levels: {sorted({q['level'] for q in questions})})")


# ---------------------------------------------------------------------------
# API handlers
# ---------------------------------------------------------------------------

def api_get_tasks(body=None):
    """Return questions for a given HSK level, in the fixed predefined order."""
    body = body or {}
    level = body.get("level", "")
    if level not in QUESTION_SETS:
        return 400, {"error": "missing or invalid level", "levels": list(QUESTION_SETS.keys())}

    db = get_db()
    all_rows = db.execute(
        "SELECT id, question_type, target_word, stimulus_context, "
        "prompt_i18n, data_json, order_idx, level "
        "FROM questions WHERE level = ? ORDER BY order_idx",
        (level,),
    ).fetchall()
    db.close()

    type_groups = {}
    for r in all_rows:
        qtype = r["question_type"]
        if qtype not in type_groups:
            type_groups[qtype] = []
        type_groups[qtype].append(r)

    tasks = []
    for qtype, _label in QUESTION_SETS[level]:
        for r in type_groups.get(qtype, []):
            tasks.append({
                "id": r["id"],
                "question_type": r["question_type"],
                "target_word": r["target_word"],
                "stimulus_context": r["stimulus_context"],
                "prompt_i18n": json.loads(r["prompt_i18n"]),
                "data_json": json.loads(r["data_json"]),
                "level": r["level"],
            })

    return 200, {"tasks": tasks, "total": len(tasks), "level": level}


def api_submit_trial(body):
    """
    Receive and store experiment data for a single trial.
    """
    session_id = body.get("session_id", "")
    question_id = body.get("question_id")
    user_language = body.get("user_language", "zh")
    participant_name = body.get("participant_name", "")
    test_level = body.get("test_level", "")
    action_log = body.get("action_log", [])
    is_correct = body.get("is_correct", -1)
    duration_ms = body.get("duration_ms", 0)
    is_last_trial = bool(body.get("is_last_trial", False))

    if not session_id:
        return 400, {"error": "missing session_id"}
    if question_id is None:
        return 400, {"error": "missing question_id"}
    if not isinstance(action_log, list):
        return 400, {"error": "action_log must be an array"}

    db = get_db()

    # 若当前浏览器已用邀请码登录，自动把这场测试绑定到该账户（支持前测/后测）
    current_user = get_session_user()
    if current_user:
        _link_session(db, current_user["id"], session_id)
        db.commit()

    # 幂等：网络重试/本地补交可能重复提交同一 (session_id, question_id)。
    # 同一会话同一题只保留首次落库的数据，避免导出时出现重复试次。
    already = db.execute(
        "SELECT id FROM experiment_data WHERE session_id = ? AND question_id = ? LIMIT 1",
        (session_id, question_id),
    ).fetchone()
    if already:
        db.close()
        return 200, {"status": "ok", "duplicate": True}

    db.execute(
        """INSERT INTO experiment_data
           (session_id, question_id, user_language, participant_name, test_level,
            action_log, is_correct, duration_ms, submitted_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session_id,
            question_id,
            user_language,
            participant_name,
            test_level,
            json.dumps(action_log, ensure_ascii=False),
            is_correct,
            duration_ms,
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    db.commit()
    db.close()

    if is_last_trial:
        try:
            export_path = save_session_export(session_id)
            print(f"[export] {export_path}")
        except Exception as exc:
            print(f"[export] failed: {exc}")

    return 201, {"status": "ok"}


def session_owner(session_id):
    """这场测试绑定的账户（邀请码 / 昵称）；未绑定返回 None。"""
    db = get_db()
    row = db.execute(
        """SELECT u.code, u.display_name
           FROM user_test_links l
           JOIN users u ON u.id = l.user_id
           WHERE l.session_id = ?
           ORDER BY l.linked_at DESC
           LIMIT 1""",
        (session_id,),
    ).fetchone()
    db.close()
    return row


def build_session_workbook(session_id):
    """Build an Excel workbook for a session and return bytes.

    注意：session_summary 只放每题汇总（含事件计数与分析摘要），**不放整段
    action_log_json**——Excel 单元格有 32767 字符上限，openpyxl 超长会静默截断，
    长作文日志会被截成非法 JSON。完整事件序列见 action_log_detail 表（一条事件一行）。
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT ed.id, ed.session_id, ed.question_id, ed.user_language,
               ed.participant_name, ed.test_level, ed.action_log, ed.is_correct,
               ed.duration_ms, ed.submitted_at,
               q.question_type, q.target_word, q.stimulus_context
        FROM experiment_data ed
        LEFT JOIN questions q ON q.id = ed.question_id
        WHERE ed.session_id = ?
        ORDER BY ed.id
        """,
        (session_id,),
    ).fetchall()
    db.close()

    if not rows:
        raise ValueError("session not found")

    owner = session_owner(session_id)
    invite_code = owner["code"] if owner else ""

    workbook = Workbook()
    summary_ws = workbook.active
    summary_ws.title = "session_summary"
    summary_ws.append([
        "session_id",
        "invite_code",
        "participant_name",
        "user_language",
        "test_level",
        "trial_index",
        "question_id",
        "question_type",
        "target_word",
        "stimulus_context",
        "is_correct",
        "duration_ms",
        "submitted_at",
        "action_log_count",
        "TypeA_同音选错",
        "TypeB_拼音拼错",
        "TypeC_反复换字",
        "TypeD_整词重打",
        "TypeE_光标跳跃修正",
        "selection_change_count",
        "analysis_summary",
    ])

    detail_ws = workbook.create_sheet("action_log_detail")
    detail_ws.append([
        "session_id",
        "invite_code",
        "participant_name",
        "trial_index",
        "question_id",
        "question_type",
        "target_word",
        "event",
        "ts",
        "event_detail_json",
    ])

    for idx, row in enumerate(rows, start=1):
        action_log = json.loads(row["action_log"]) if row["action_log"] else []
        analysis_summary = {}
        type_counts = {f"Type{letter}": 0 for letter in "ABCDE"}
        selection_change_count = 0
        for event in action_log:
            if event.get("event") == "analysis_summary":
                analysis_summary = event or {}
                selection_change_count = event.get("selection_changes", 0)
            if event.get("event") == "modification_marker":
                marker_type = event.get("type")
                if marker_type in type_counts:
                    type_counts[marker_type] += 1

        question_type = row["question_type"] or ""
        is_selection = question_type in {
            "selection_radical", "selection_phonetic", "selection_context", "selection_graphic",
        }
        if is_selection:
            # 选择题不存在打字修改行为（TypeA–E），仅统计选项更改次数
            type_counts = {k: 0 for k in type_counts}
        else:
            # 打字/作文题不存在选项更改行为
            selection_change_count = 0

        summary_ws.append([
            row["session_id"],
            invite_code,
            row["participant_name"],
            row["user_language"],
            row["test_level"],
            idx,
            row["question_id"],
            row["question_type"],
            row["target_word"],
            row["stimulus_context"],
            row["is_correct"],
            row["duration_ms"],
            row["submitted_at"],
            len(action_log),
            type_counts["TypeA"],
            type_counts["TypeB"],
            type_counts["TypeC"],
            type_counts["TypeD"],
            type_counts["TypeE"],
            selection_change_count,
            json.dumps(analysis_summary, ensure_ascii=False),
        ])

        for event in action_log:
            detail_ws.append([
                row["session_id"],
                invite_code,
                row["participant_name"],
                idx,
                row["question_id"],
                row["question_type"],
                row["target_word"],
                event.get("event"),
                event.get("ts"),
                json.dumps(event, ensure_ascii=False),
            ])

    buf = io.BytesIO()
    workbook.save(buf)
    return buf.getvalue()


def export_folder_for(code):
    """导出子目录名：按邀请码分文件夹；未绑定的放 _unlinked。"""
    safe = re.sub(r"[^A-Z0-9_-]", "", (code or "").upper())
    return safe or "_unlinked"


def save_session_export(session_id, output_dir=None):
    """Persist a session workbook to disk and return the file path.

    路径形如 exports/<邀请码>/session_<id前8位>_<时间>.xlsx；
    未绑定账户的测试放到 exports/_unlinked/。
    """
    if output_dir is None:
        output_dir = EXPORTS_DIR
    owner = session_owner(session_id)
    folder = os.path.join(output_dir, export_folder_for(owner["code"] if owner else ""))
    os.makedirs(folder, exist_ok=True)
    filename = f"session_{session_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    path = os.path.join(folder, filename)
    with open(path, "wb") as f:
        f.write(build_session_workbook(session_id))
    return path


def api_session_init(_body=None):
    """Generate a new session ID."""
    return 200, {"session_id": str(uuid.uuid4())}


def api_export_session(session_id_or_body):
    """Generate an Excel workbook for a completed session and persist it on disk."""
    if isinstance(session_id_or_body, dict):
        session_id = session_id_or_body.get("session_id", "")
    else:
        session_id = session_id_or_body or ""

    if not session_id:
        return 400, {"error": "missing session_id"}

    try:
        export_path = save_session_export(session_id)
    except ValueError:
        return 404, {"error": "session not found"}

    return 200, {"status": "ok", "path": export_path}


# ---------------------------------------------------------------------------
# Accounts — 邀请码登录（无密码）、绑定正式测试会话
# ---------------------------------------------------------------------------

def set_request_context(**ctx):
    """记录每个请求的上下文（IP / 协议 / Cookie / UA）。"""
    _request_state.value = ctx


def get_request_context():
    return getattr(_request_state, "value", {}) or {}


def _utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _utc_after(seconds):
    return datetime.fromtimestamp(time.time() + seconds, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def parse_cookies(header):
    cookies = {}
    for part in (header or "").split(";"):
        if "=" in part:
            key, value = part.split("=", 1)
            cookies[key.strip()] = value.strip()
    return cookies


def normalize_invite_code(raw):
    """邀请码统一为大写，忽略空格与连字符（abcd-2345 → ABCD2345）。"""
    return re.sub(r"[^A-Z0-9]", "", (raw or "").upper())


def _rate_limited(ip):
    entry = _login_failures.get(ip)
    if not entry:
        return False
    count, first = entry
    if time.time() - first > LOGIN_FAIL_WINDOW:
        _login_failures.pop(ip, None)
        return False
    return count >= LOGIN_FAIL_LIMIT


def _record_login_failure(ip):
    now = time.time()
    count, first = _login_failures.get(ip, (0, now))
    if now - first > LOGIN_FAIL_WINDOW:
        count, first = 0, now
    _login_failures[ip] = (count + 1, first)


def _clear_login_failures(ip):
    _login_failures.pop(ip, None)


def _session_cookie(token, max_age):
    secure = get_request_context().get("scheme", "http") == "https"
    parts = [
        f"{SESSION_COOKIE}={token}",
        "Path=/",
        "HttpOnly",
        "SameSite=Lax",
        f"Max-Age={max_age}",
    ]
    if secure:
        parts.append("Secure")
    return ("Set-Cookie", "; ".join(parts))


def _clear_cookie():
    return _session_cookie("", 0)


def get_session_user():
    """从 Cookie 找出当前登录用户；未登录/过期返回 None。"""
    token = parse_cookies(get_request_context().get("cookie", "")).get(SESSION_COOKIE)
    if not token:
        return None
    db = get_db()
    row = db.execute(
        """SELECT u.* FROM auth_sessions s
           JOIN users u ON u.id = s.user_id
           WHERE s.token_hash = ? AND s.expires_at > ?""",
        (hash_token(token), _utc_now()),
    ).fetchone()
    db.close()
    return row


def _public_user(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "display_name": row["display_name"],
        "level": row["level"],
        "role": row["role"],
    }


def _linked_tests(user_id):
    """该账户绑定过的正式测试及各场完成情况（供账户页展示）。"""
    db = get_db()
    rows = db.execute(
        """SELECT l.session_id,
                  l.linked_at,
                  COUNT(e.id) AS answered,
                  COALESCE(SUM(CASE WHEN e.is_correct = 1 THEN 1 ELSE 0 END), 0) AS correct,
                  MAX(e.submitted_at) AS last_at,
                  MAX(e.test_level) AS level
           FROM user_test_links l
           LEFT JOIN experiment_data e ON e.session_id = l.session_id
           WHERE l.user_id = ?
           GROUP BY l.session_id, l.linked_at
           ORDER BY COALESCE(last_at, l.linked_at) DESC""",
        (user_id,),
    ).fetchall()
    db.close()
    return [
        {
            "session_id": r["session_id"],
            "linked_at": r["linked_at"],
            "answered": r["answered"],
            "correct": r["correct"],
            "last_at": r["last_at"],
            "level": r["level"] or "",
        }
        for r in rows
    ]


def _link_session(db, user_id, session_id):
    """把一场正式测试绑定到账户（幂等）。"""
    cursor = db.execute(
        "INSERT OR IGNORE INTO user_test_links (user_id, session_id) VALUES (?, ?)",
        (user_id, session_id),
    )
    return cursor.rowcount > 0


def delete_user(user_id):
    """删除账户及其关联的登录会话/测试绑定（正式测试数据 experiment_data 保留）。"""
    db = get_db()
    db.execute("DELETE FROM auth_sessions WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM user_test_links WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()
    db.close()


def api_auth_code(body):
    """邀请码登录：首次使用即激活；可同时绑定当前测试会话。"""
    ctx = get_request_context()
    ip = ctx.get("ip", "")
    if _rate_limited(ip):
        return 429, {"error": "too_many_attempts"}

    code = normalize_invite_code(body.get("code"))
    if not (INVITE_CODE_MIN <= len(code) <= INVITE_CODE_MAX):
        _record_login_failure(ip)
        return 400, {"error": "invalid_code"}

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE code = ?", (code,)).fetchone()
    if not user:
        db.close()
        _record_login_failure(ip)
        return 400, {"error": "invalid_code"}
    _clear_login_failures(ip)

    display_name = (body.get("display_name") or "").strip()[:40]
    if display_name and not user["display_name"]:
        db.execute("UPDATE users SET display_name = ? WHERE id = ?", (display_name, user["id"]))
        user = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()

    linked = False
    session_id = (body.get("session_id") or "").strip()
    if session_id:
        linked = _link_session(db, user["id"], session_id)

    token = secrets.token_urlsafe(32)
    now = _utc_now()
    db.execute(
        "INSERT INTO auth_sessions (token_hash, user_id, created_at, expires_at, user_agent) "
        "VALUES (?, ?, ?, ?, ?)",
        (hash_token(token), user["id"], now, _utc_after(SESSION_TTL_SECONDS),
         (ctx.get("user_agent") or "")[:200]),
    )
    db.execute(
        "UPDATE users SET last_login_at = ?, activated_at = COALESCE(activated_at, ?) WHERE id = ?",
        (now, now, user["id"]),
    )
    db.commit()
    db.close()

    return 200, {
        "status": "ok",
        "user": _public_user(user),
        "linked": linked,
        "tests": _linked_tests(user["id"]),
    }, [_session_cookie(token, SESSION_TTL_SECONDS)]


def api_auth_me(_body=None):
    user = get_session_user()
    if not user:
        return 401, {"error": "not_logged_in"}
    return 200, {"user": _public_user(user), "tests": _linked_tests(user["id"])}


def api_auth_logout(_body=None):
    token = parse_cookies(get_request_context().get("cookie", "")).get(SESSION_COOKIE)
    if token:
        db = get_db()
        db.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (hash_token(token),))
        db.commit()
        db.close()
    return 200, {"status": "ok"}, [_clear_cookie()]


def api_auth_link(body):
    """已登录状态下，把一场新的正式测试绑定到账户（前测/后测）。"""
    user = get_session_user()
    if not user:
        return 401, {"error": "not_logged_in"}
    session_id = (body.get("session_id") or "").strip()
    if not session_id:
        return 400, {"error": "missing session_id"}
    db = get_db()
    linked = _link_session(db, user["id"], session_id)
    db.commit()
    db.close()
    return 200, {"status": "ok", "linked": linked, "tests": _linked_tests(user["id"])}


def api_auth_profile(body):
    """修改昵称（不收集真实姓名）。"""
    user = get_session_user()
    if not user:
        return 401, {"error": "not_logged_in"}
    name = (body.get("display_name") or "").strip()[:40]
    if not name:
        return 400, {"error": "missing_display_name"}
    db = get_db()
    db.execute("UPDATE users SET display_name = ? WHERE id = ?", (name, user["id"]))
    db.commit()
    updated = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    db.close()
    return 200, {"status": "ok", "user": _public_user(updated), "tests": _linked_tests(updated["id"])}


# ---------------------------------------------------------------------------
# Static file serving
# ---------------------------------------------------------------------------

MIME = {
    ".html": "text/html; charset=utf-8",
    ".css":  "text/css; charset=utf-8",
    ".js":   "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png":  "image/png",
    ".jpg":  "image/jpeg",
    ".svg":  "image/svg+xml",
    ".ico":  "image/x-icon",
    ".mp3":  "audio/mpeg",
    ".wav":  "audio/wav",
}


def serve_static(path):
    """Serve a file from the static directory."""
    safe = os.path.normpath(path).lstrip("/\\")
    # STATIC_DIR is .../static/, strip a leading "static/" (or "static\\") prefix
    if safe.startswith(("static/", "static\\")):
        safe = safe[len("static/"):]
    elif safe == "static":
        safe = ""
    filepath = os.path.join(STATIC_DIR, safe)

    # Guard against path traversal outside the static directory
    if not filepath.startswith(os.path.abspath(STATIC_DIR)):
        return None

    if not os.path.isfile(filepath):
        return None

    ext = os.path.splitext(filepath)[1].lower()
    content_type = MIME.get(ext, "application/octet-stream")

    with open(filepath, "rb") as f:
        return content_type, f.read()


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

API_ROUTES = {
    "/api/get_tasks":        ("GET",  api_get_tasks),
    "/api/submit_trial":     ("POST", api_submit_trial),
    "/api/session/init":     ("GET",  api_session_init),
    "/api/export_session":   ("POST", api_export_session),
    "/api/auth/code":        ("POST", api_auth_code),
    "/api/auth/me":          ("GET",  api_auth_me),
    "/api/auth/logout":      ("POST", api_auth_logout),
    "/api/auth/link":        ("POST", api_auth_link),
    "/api/auth/profile":     ("POST", api_auth_profile),
}


def route(method, path, body):
    key = path.rstrip("/")
    entry = API_ROUTES.get(key)
    if entry:
        if entry[0] != method:
            # 路径存在但方法不对：返回 405（而不是落到静态文件 404）
            return 405, {"error": "method not allowed"}
        return entry[1](body)

    # Static files
    if method == "GET":
        if path == "/" or path == "":
            path = "index.html"
        result = serve_static(path)
        if result:
            return 200, result
        return 404, {"error": "not found"}

    return 405, {"error": "method not allowed"}


# ---------------------------------------------------------------------------
# HTTP Server
# ---------------------------------------------------------------------------

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def _handle(self, method):
        parsed = urlparse(self.path)
        path = parsed.path
        body = {}

        # 请求上下文（限流按 IP、Cookie 找登录态、https 时给 Cookie 加 Secure）
        set_request_context(
            ip=self.client_address[0] if self.client_address else "",
            scheme="https" if self.headers.get("X-Forwarded-Proto") == "https" else "http",
            cookie=self.headers.get("Cookie", ""),
            user_agent=self.headers.get("User-Agent", ""),
        )

        if method == "POST":
            length = int(self.headers.get("Content-Length", 0))
            if length > 0:
                raw = self.rfile.read(length)
                try:
                    body = json.loads(raw)
                except json.JSONDecodeError:
                    self._send_json(400, {"error": "invalid json"})
                    return
        elif method == "GET" and path.startswith("/api/"):
            body = {k: (v[0] if len(v) == 1 else v) for k, v in parse_qs(parsed.query).items()}

        result = route(method, path, body)
        if len(result) == 3:
            status, payload, extra_headers = result
        else:
            status, payload = result
            extra_headers = []

        if isinstance(payload, tuple):
            if len(payload) == 2:
                content_type, data = payload
                filename = None
            else:
                content_type, data, filename = payload
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", len(data))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            for key, value in extra_headers:
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)
        else:
            self._send_json(status, payload, extra_headers)

    def _send_json(self, status, data, extra_headers=None):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        for key, value in (extra_headers or []):
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, format, *args):
        if "/api/" in (args[0] if args else ""):
            print(f"[api] {args[0]}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # init_db 全部使用 CREATE TABLE IF NOT EXISTS，可重复执行：
    # 新库直接建表，旧库补齐后加的 account 表
    _fresh_db = not os.path.exists(DB_PATH)
    init_db()
    if _fresh_db:
        print(f"[db] Initialised {DB_PATH}")

    # 旧库补充新列（幂等），再同步题库
    migrate_schema()
    sync_questions_to_db()

    print(f"[srv] http://0.0.0.0:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
