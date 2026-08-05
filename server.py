#!/usr/bin/env python3
"""CHLL Chinese character E-writing diagnosis system — Backend v2.

Loads questions from data/questions/<type>/questions.json directories.
Serves static files and API endpoints.
Pure stdlib: http.server + sqlite3 + json.
"""

import io
import json
import os
import smtplib
import sqlite3
import uuid
import zipfile
from datetime import datetime, timezone
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate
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

# ── 部署配置（环境变量） ──────────────────────────────────
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")        # 管理员下载接口口令
SMTP_HOST = os.environ.get("SMTP_HOST", "")            # 邮件推送：SMTP 服务器
SMTP_PORT = int(os.environ.get("SMTP_PORT", "465"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
MAIL_TO = os.environ.get("MAIL_TO", "")                # 研究者收件邮箱
MAIL_FROM = os.environ.get("MAIL_FROM", SMTP_USER)

# ── Question sets (by HSK level, in presentation order) ──
# 两套题库：hsk12（学习中文6个月~1年）、hsk34（学习中文1.5~2年）。
# 作文题 (essay) 已启用：看图写话，两级别共用同一话题（见 data/questions/<level>/essay/）。
QUESTION_SETS = {
    "hsk12": [
        ("selection_radical",    "T1 形旁辨析"),
        ("pinyin_input",         "T2 拼音输入"),
        ("selection_phonetic",   "T3 模糊音判断"),
        ("selection_context",    "T4 语境选词"),
        ("selection_graphic",    "T5 形近字辨识"),
        ("essay",                "T6 看图写话"),
    ],
    "hsk34": [
        ("selection_radical",    "T1 形旁辨析"),
        ("pinyin_input",         "T2 拼音输入"),
        ("selection_phonetic",   "T3 模糊音判断"),
        ("selection_context",    "T4 语境选词"),
        ("selection_graphic",    "T5 形近字辨识"),
        ("essay",                "T6 看图写话"),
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
    """首次运行或某个级别的题库为空时，把磁盘题目写入数据库。

    注意：绝不清空已收集的 experiment_data —— 服务器每次重启/重部署都会调用本函数。
    旧题库（level='legacy'）保留不动；新级别题库只在缺失时插入一次。
    """
    db = get_db()
    questions = load_questions_from_disk()

    if not questions:
        print("[warn] No questions found on disk")
        db.close()
        return

    existing_levels = {
        r["level"] for r in db.execute("SELECT DISTINCT level FROM questions").fetchall()
    }
    new_levels = {q["level"] for q in questions}
    missing = new_levels - existing_levels

    if not missing:
        print(f"[db] Questions already present for {sorted(new_levels)}, skip sync (preserve experiment data)")
        db.close()
        return

    inserted = 0
    for q in questions:
        if q["level"] not in missing:
            continue

        # Extract type-specific data
        data_json = {}
        data_keys = [
            "options", "show_pinyin", "stimulus_pinyin", "phonetic_trap",
            "stimulus_i18n",
            "scenario_i18n", "hints_i18n", "min_chars", "max_chars",
            "time_limit_seconds", "chat_style", "images",
        ]
        for key in data_keys:
            if key in q:
                data_json[key] = q[key]

        db.execute(
            """INSERT INTO questions
               (question_type, target_word, stimulus_context,
                prompt_i18n, data_json, order_idx, level)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                q["question_type"],
                q.get("target_word", ""),
                q.get("stimulus_context", ""),
                json.dumps(q.get("prompt_i18n", {}), ensure_ascii=False),
                json.dumps(data_json, ensure_ascii=False),
                q.get("order_idx", 0),
                q["level"],
            ),
        )
        inserted += 1

    db.commit()
    db.close()
    print(f"[db] Synced {inserted} new questions to database (levels: {sorted(missing)})")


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
            send_session_email(session_id, export_path, body.get("participant_name", ""))
        except Exception as exc:
            print(f"[export] failed: {exc}")

    return 201, {"status": "ok"}


def build_session_workbook(session_id):
    """Build an Excel workbook for a session and return bytes."""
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

    workbook = Workbook()
    summary_ws = workbook.active
    summary_ws.title = "session_summary"
    summary_ws.append([
        "session_id",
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
        "action_log_json",
    ])

    detail_ws = workbook.create_sheet("action_log_detail")
    detail_ws.append([
        "session_id",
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
            json.dumps(action_log, ensure_ascii=False),
        ])

        for event in action_log:
            detail_ws.append([
                row["session_id"],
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


def save_session_export(session_id, output_dir=None):
    """Persist a session workbook to disk and return the file path."""
    if output_dir is None:
        output_dir = EXPORTS_DIR
    os.makedirs(output_dir, exist_ok=True)
    filename = f"session_{session_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    path = os.path.join(output_dir, filename)
    with open(path, "wb") as f:
        f.write(build_session_workbook(session_id))
    return path


# ---------------------------------------------------------------------------
# Deployment extras: email push + admin download
# ---------------------------------------------------------------------------

def send_session_email(session_id, xlsx_path, participant_name=""):
    """把会话 Excel 作为附件发送到研究者邮箱。未配置 SMTP 或发送失败时仅记日志。"""
    if not (SMTP_HOST and SMTP_USER and SMTP_PASS and MAIL_TO):
        print("[mail] SMTP not configured, skip email")
        return

    msg = MIMEMultipart()
    msg["From"] = MAIL_FROM or SMTP_USER
    msg["To"] = MAIL_TO
    msg["Subject"] = f"[CHLL测试] 新数据 session_{session_id[:8]}"
    msg["Date"] = formatdate(localtime=True)
    msg.attach(MIMEText(
        f"新完成一场测试。\n会话: {session_id}\n被试: {participant_name or '（未填写）'}\n"
        f"附件为该会话完整行为数据 Excel，共两个工作表（session_summary / action_log_detail）。",
        "plain", "utf-8",
    ))
    with open(xlsx_path, "rb") as f:
        attachment = MIMEApplication(
            f.read(),
            _subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        attachment.add_header("Content-Disposition", "attachment",
                              filename=os.path.basename(xlsx_path))
        msg.attach(attachment)

    try:
        if SMTP_PORT == 465:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as server:
                server.login(SMTP_USER, SMTP_PASS)
                server.send_message(msg)
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
                server.starttls()
                server.login(SMTP_USER, SMTP_PASS)
                server.send_message(msg)
        print(f"[mail] sent to {MAIL_TO}")
    except Exception as exc:
        print(f"[mail] failed: {exc}")


def api_admin_sessions(body):
    """带口令的管理员接口：把所有会话 Excel 打包成 zip 下载。"""
    token = (body or {}).get("token", "")
    if not ADMIN_TOKEN or token != ADMIN_TOKEN:
        return 403, {"error": "forbidden"}

    if not os.path.isdir(EXPORTS_DIR):
        return 404, {"error": "no exports yet"}

    files = sorted(
        name for name in os.listdir(EXPORTS_DIR)
        if name.endswith(".xlsx") and name.startswith("session_")
    )
    if not files:
        return 404, {"error": "no exports yet"}

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in files:
            zf.write(os.path.join(EXPORTS_DIR, name), name)
    return 200, ("application/zip", buf.getvalue(), "all_sessions.zip")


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
    "/api/admin/sessions":   ("GET",  api_admin_sessions),
}


def route(method, path, body):
    key = path.rstrip("/")
    entry = API_ROUTES.get(key)
    if entry and entry[0] == method:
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

        status, payload = route(method, path, body)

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
            self.end_headers()
            self.wfile.write(data)
        else:
            self._send_json(status, payload)

    def _send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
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
    if not os.path.exists(DB_PATH):
        init_db()
        print(f"[db] Initialised {DB_PATH}")

    # 旧库补充新列（幂等），再同步题库
    migrate_schema()
    sync_questions_to_db()

    print(f"[srv] http://0.0.0.0:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
