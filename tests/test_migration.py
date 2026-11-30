#!/usr/bin/env python3
"""迁移验证：模拟线上旧库（无 level/test_level 列、旧14题、真实数据），
执行 migrate_schema + sync_questions_to_db，确认旧数据保留、新题库加入。

使用独立临时 DATA_DIR，不会动项目根目录的 data.db。
"""
import importlib.util
import os
import shutil
import sqlite3
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DIR = tempfile.mkdtemp(prefix="chll_migration_")
os.environ["DATA_DIR"] = TEST_DIR
DB = os.path.join(TEST_DIR, "data.db")

# 1) 旧 schema 建库
old_schema = """
CREATE TABLE questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_type TEXT NOT NULL,
    target_word TEXT NOT NULL DEFAULT '',
    stimulus_context TEXT NOT NULL DEFAULT '',
    prompt_i18n TEXT NOT NULL DEFAULT '{}',
    data_json TEXT NOT NULL DEFAULT '{}',
    order_idx INTEGER DEFAULT 0
);
CREATE TABLE experiment_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    question_id INTEGER NOT NULL,
    user_language TEXT NOT NULL DEFAULT 'zh',
    participant_name TEXT NOT NULL DEFAULT '',
    action_log TEXT NOT NULL,
    is_correct INTEGER DEFAULT 0,
    duration_ms INTEGER DEFAULT 0,
    submitted_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (question_id) REFERENCES questions(id)
);
"""
if os.path.exists(DB):
    os.remove(DB)
sqlite3.connect(DB).executescript(old_schema)
conn = sqlite3.connect(DB)
for i in range(1, 15):
    conn.execute(
        "INSERT INTO questions (question_type, target_word, stimulus_context, "
        "prompt_i18n, data_json, order_idx) VALUES (?, ?, ?, ?, ?, ?)",
        ("selection_radical", f"旧题{i}", "旧题干", "{}", "{}", i),
    )
conn.execute(
    "INSERT INTO experiment_data (session_id, question_id, participant_name, "
    "user_language, action_log, is_correct, duration_ms) "
    "VALUES (?, ?, ?, ?, ?, ?, ?)",
    ("real-session-001", 1, "真实被试", "vi", "[]", 1, 1234),
)
conn.commit()
conn.close()
print("旧库建立：14 题 + 1 条真实数据")

# 2) 迁移 + 同步
spec = importlib.util.spec_from_file_location("server", os.path.join(ROOT, "server.py"))
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)
server.migrate_schema()
server.sync_questions_to_db()

# 3) 验证
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
q = conn.execute("SELECT level, COUNT(*) c FROM questions GROUP BY level ORDER BY level").fetchall()
exp = conn.execute("SELECT COUNT(*) c FROM experiment_data").fetchone()["c"]
cols = [r["name"] for r in conn.execute("PRAGMA table_info(experiment_data)").fetchall()]
conn.close()
dist = {r["level"]: r["c"] for r in q}
print("迁移后 questions 分布:", dist)
print("experiment_data 保留:", exp, "条; test_level 列存在:", "test_level" in cols)
assert {"legacy", "hsk12", "hsk34"} <= set(dist.keys()), dist
assert dist["legacy"] == 14 and dist["hsk12"] == 17 and dist["hsk34"] == 17, dist
assert exp == 1 and "test_level" in cols
print("✅ 迁移验证通过：旧14题保留为 legacy，新34题已加入，实验数据完好")

shutil.rmtree(TEST_DIR, ignore_errors=True)
