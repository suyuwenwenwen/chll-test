#!/usr/bin/env python3
"""验证 UPSERT：模拟服务器旧库（hsk12/hsk34 各16题、无 stimulus_i18n、essay=1），
跑 sync_questions_to_db 后应更新为 17题/级、essay=2、含 stimulus_i18n，且题目 id 不变。

使用独立临时 DATA_DIR，不会动项目根目录的 data.db。
"""
import importlib.util
import json
import os
import shutil
import sqlite3
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DIR = tempfile.mkdtemp(prefix="chll_upsert_")
os.environ["DATA_DIR"] = TEST_DIR
DB = os.path.join(TEST_DIR, "data.db")

# 1) 建"旧版"库：hsk12/hsk34 各 16 题（essay=1，无 stimulus_i18n），加 1 条真实数据
conn = sqlite3.connect(DB)
conn.execute("""CREATE TABLE questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_type TEXT NOT NULL, target_word TEXT NOT NULL DEFAULT '',
    stimulus_context TEXT NOT NULL DEFAULT '', prompt_i18n TEXT NOT NULL DEFAULT '{}',
    data_json TEXT NOT NULL DEFAULT '{}', order_idx INTEGER DEFAULT 0,
    level TEXT NOT NULL DEFAULT 'legacy')""")
conn.execute("""CREATE TABLE experiment_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
    question_id INTEGER NOT NULL, user_language TEXT NOT NULL DEFAULT 'zh',
    participant_name TEXT NOT NULL DEFAULT '', test_level TEXT NOT NULL DEFAULT '',
    action_log TEXT NOT NULL, is_correct INTEGER DEFAULT 0,
    duration_ms INTEGER DEFAULT 0, submitted_at TEXT NOT NULL DEFAULT (datetime('now')))""")

qid = 0
for level in ("hsk12", "hsk34"):
    for i in range(16):
        qid += 1
        qtype = "essay" if i == 15 else "selection_radical"
        conn.execute(
            "INSERT INTO questions (question_type, target_word, stimulus_context, prompt_i18n, data_json, order_idx, level) VALUES (?,?,?,?,?,?,?)",
            (qtype, f"旧{i}", "旧题干", "{}", "{}", i, level),
        )
conn.execute(
    "INSERT INTO experiment_data (session_id, question_id, participant_name, test_level, action_log, is_correct, duration_ms) VALUES (?,?,?,?,?,?,?)",
    ("real-session-001", 1, "真实被试", "hsk12", "[]", 1, 100),
)
conn.commit()
ids_before = {r[0] for r in conn.execute("SELECT id FROM questions").fetchall()}
print(f"旧库：hsk12/hsk34 各 16 题，共 {len(ids_before)} 题 + 1 条真实数据")

# 2) 跑 server.sync_questions_to_db（UPSERT）
spec = importlib.util.spec_from_file_location("server", os.path.join(ROOT, "server.py"))
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)
server.sync_questions_to_db()

# 3) 验证
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
dist = {}
for r in conn.execute("SELECT level, COUNT(*) c FROM questions GROUP BY level"):
    dist[r["level"]] = r["c"]
ids_after = {r["id"] for r in conn.execute("SELECT id FROM questions").fetchall()}
essay_counts = {}
for r in conn.execute("SELECT level, COUNT(*) c FROM questions WHERE question_type='essay' GROUP BY level"):
    essay_counts[r["level"]] = r["c"]
exp = conn.execute("SELECT COUNT(*) c FROM experiment_data").fetchone()["c"]
# 检查 stimulus_i18n 是否同步进 data_json
row = conn.execute("SELECT data_json FROM questions WHERE level='hsk12' AND question_type='selection_radical' LIMIT 1").fetchone()
conn.close()

print("分布:", dist)
print("essay 数:", essay_counts)
print("experiment_data 保留:", exp)
print("旧 id 全部保留:", ids_before <= ids_after, f"(新增 {len(ids_after - ids_before)} 个 id)")
print("含 stimulus_i18n:", "stimulus_i18n" in json.loads(row["data_json"]))

assert dist == {"hsk12": 17, "hsk34": 17}, dist
assert essay_counts == {"hsk12": 2, "hsk34": 2}, essay_counts
assert exp == 1
assert ids_before <= ids_after, "旧题目 id 必须全部保留（保护实验数据引用）"
assert len(ids_after - ids_before) == 2, "应仅新增 2 个 id"
assert "stimulus_i18n" in json.loads(row["data_json"])
print("✅ UPSERT 验证通过：旧16题更新为新17题、旧 id 保留、实验数据完好、翻译字段已同步")

shutil.rmtree(TEST_DIR, ignore_errors=True)
