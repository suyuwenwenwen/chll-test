#!/usr/bin/env python3
"""Test script for server API logic — no HTTP server needed.

覆盖：双级别题库（hsk12 / hsk34）、level 过滤、作文题、test_level 存储、导出。

注意：测试使用独立的临时 DATA_DIR（DATA_DIR 环境变量），**不会**动项目根目录的
data.db 与 exports/。
"""

import json
import os
import shutil
import sys
import tempfile

from openpyxl import load_workbook

# Ensure emoji/UTF-8 output works on Windows consoles (GBK default)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 独立临时数据目录：必须在 import server 之前设置（server.py 在导入时读取 DATA_DIR）
TEST_DATA_DIR = tempfile.mkdtemp(prefix="chll_test_")
os.environ["DATA_DIR"] = TEST_DATA_DIR

# Import from server module
import importlib.util
spec = importlib.util.spec_from_file_location(
    "server", os.path.join(ROOT, "server.py")
)
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)

assert server.DB_PATH.startswith(TEST_DATA_DIR), "tests must not touch the real data.db"

# Test 1: Init DB
server.init_db()
print("✅ Test 1: init_db() passed")

# Test 2: Load questions from disk (two levels)
questions = server.load_questions_from_disk()
print(f"✅ Test 2: Loaded {len(questions)} questions from disk")
assert len(questions) > 0, "No questions loaded!"

levels = {}
for q in questions:
    lv = q.get("level", "unknown")
    levels.setdefault(lv, []).append(q)
assert set(levels.keys()) == {"hsk12", "hsk34"}, f"Levels: {levels.keys()}"

for lv in ("hsk12", "hsk34"):
    type_counts = {}
    for q in levels[lv]:
        t = q.get("question_type", "unknown")
        type_counts[t] = type_counts.get(t, 0) + 1
    print(f"  {lv}: {len(levels[lv])} questions -> {type_counts}")
    assert len(levels[lv]) == 17, f"{lv} should have 17 questions"
    assert type_counts["essay"] == 2, f"{lv} should include 2 essays"
    for t in ("selection_radical", "pinyin_input", "selection_phonetic",
              "selection_context", "selection_graphic"):
        assert type_counts.get(t) == 3, f"{lv}/{t} should have 3 questions"

# Test 3: Sync to DB
server.sync_questions_to_db()
db = server.get_db()
count = db.execute("SELECT COUNT(*) as c FROM questions").fetchone()["c"]
levels_in_db = {
    r["level"] for r in db.execute("SELECT DISTINCT level FROM questions").fetchall()
}
db.close()
assert count == len(questions), f"DB has {count}, expected {len(questions)}"
assert {"hsk12", "hsk34"} <= levels_in_db
print(f"✅ Test 3: Synced {count} questions to DB (levels: {sorted(levels_in_db)})")

# Test 3b: 幂等——再次同步不应重复插入
server.sync_questions_to_db()
db = server.get_db()
count2 = db.execute("SELECT COUNT(*) as c FROM questions").fetchone()["c"]
db.close()
assert count2 == count, f"Resync changed count {count} -> {count2}"
print(f"✅ Test 3b: Resync is idempotent (still {count2})")

# Test 4: API get_tasks — missing level → 400
status, result = server.api_get_tasks()
assert status == 400, f"Expected 400, got {status}"
print("✅ Test 4: api_get_tasks without level returns 400")

# Test 4b: API get_tasks — per level
for lv in ("hsk12", "hsk34"):
    status, result = server.api_get_tasks({"level": lv})
    assert status == 200
    assert result["total"] == 17, f"{lv} total = {result['total']}"
    assert result["level"] == lv
    qtypes = [t["question_type"] for t in result["tasks"]]
    assert qtypes[-1] == "essay", f"{lv} last task should be essay, got {qtypes[-1]}"
    assert qtypes[0] == "selection_radical", f"{lv} first task should be selection_radical"
    # 固定顺序（与磁盘一致）
    expected_seq = [(q.get("question_type"), q.get("target_word", "")) for q in levels[lv]]
    actual_seq = [(t["question_type"], t["target_word"]) for t in result["tasks"]]
    assert actual_seq == expected_seq
    print(f"✅ Test 4b: api_get_tasks(level={lv}) returns {result['total']} tasks, "
          f"first={qtypes[0]}, last={qtypes[-1]}")

# Verify task structure & essay topic pool (two essays share a topic pool)
task = result["tasks"][-1]
assert "id" in task and "data_json" in task and "level" in task
essay_types = [t for t in result["tasks"] if t["question_type"] == "essay"]
assert len(essay_types) == 2, f"Should be 2 essays, got {len(essay_types)}"
for et in essay_types:
    topics = et["data_json"].get("topics", [])
    assert len(topics) == 5, f"Essay should carry 5 topics, got {len(topics)}"
    for topic in topics:
        assert topic.get("id") and topic.get("emoji"), "topic needs id + emoji"
        assert "title_i18n" in topic and "scenario_i18n" in topic
        assert "prompt_i18n" in topic and "hints_i18n" in topic
        assert "zh" in topic["hints_i18n"], "hints must include Chinese"
    assert "images" in et["data_json"] and et["data_json"]["images"] == [], "essay images should be empty"
print(f"  Essays: {len(essay_types)} questions, each with {len(essay_types[0]['data_json']['topics'])} topics")
print(f"  Topic sample: {essay_types[0]['data_json']['topics'][0]['emoji']} {essay_types[0]['data_json']['topics'][0]['title_i18n']['zh']}")

# Verify stimulus_i18n present on a selection question
sel_task = next(t for t in result["tasks"] if t["question_type"] == "selection_radical")
assert "stimulus_i18n" in sel_task["data_json"], "selection task should carry stimulus_i18n"
print(f"  selection_radical carries stimulus_i18n: yes")

# Test 5: API session_init
status, result = server.api_session_init()
assert status == 200
assert "session_id" in result
print(f"✅ Test 5: api_session_init returns session_id: {result['session_id'][:8]}...")

# Test 6: API submit_trial (with test_level)
status, result = server.api_submit_trial({
    "session_id": "test-session-001",
    "question_id": 1,
    "participant_name": "测试用户",
    "user_language": "zh",
    "test_level": "hsk12",
    "action_log": [
        {"event": "stimulus_onset", "ts": 0},
        {"event": "preview_option", "idx": 0, "ts": 1234},
        {"event": "select_option", "idx": 0, "is_correct": True, "ts": 2345},
    ],
    "is_correct": 1,
    "duration_ms": 2345,
})
assert status == 201
print(f"✅ Test 6: api_submit_trial status={status}")

# Verify stored data
db = server.get_db()
row = db.execute(
    "SELECT * FROM experiment_data WHERE session_id = ?", ("test-session-001",)
).fetchone()
db.close()
assert row is not None
log = json.loads(row["action_log"])
assert len(log) == 3
assert log[0]["event"] == "stimulus_onset"
assert row["is_correct"] == 1
assert row["participant_name"] == "测试用户"
assert row["test_level"] == "hsk12"
print(f"  Stored: is_correct={row['is_correct']}, test_level={row['test_level']}")

# Test 6b: 幂等——网络重试/补交重复提交同一 (session, question) 不应新增记录
status, result = server.api_submit_trial({
    "session_id": "test-session-001",
    "question_id": 1,
    "participant_name": "测试用户",
    "user_language": "zh",
    "test_level": "hsk12",
    "action_log": [{"event": "stimulus_onset", "ts": 0}],
    "is_correct": 1,
    "duration_ms": 2345,
})
db = server.get_db()
dup_count = db.execute(
    "SELECT COUNT(*) c FROM experiment_data WHERE session_id = ? AND question_id = ?",
    ("test-session-001", 1),
).fetchone()["c"]
db.close()
assert status == 200 and result.get("duplicate") is True
assert dup_count == 1, f"duplicate submission stored {dup_count} rows"
print(f"✅ Test 6b: duplicate submit is idempotent (rows={dup_count})")

# Test 7: auto-export on final trial
session_id = "test-session-auto-export"
for qid, correct in [(1, 1), (2, 0)]:
    server.api_submit_trial({
        "session_id": session_id,
        "question_id": qid,
        "participant_name": "自动导出用户",
        "user_language": "zh",
        "test_level": "hsk34",
        "action_log": [{"event": "stimulus_onset", "ts": 0}],
        "is_correct": correct,
        "duration_ms": 1000,
        "is_last_trial": True,
    })
export_dir = server.EXPORTS_DIR
os.makedirs(export_dir, exist_ok=True)
unlinked_dir = os.path.join(export_dir, "_unlinked")
created_files = [
    name for name in os.listdir(unlinked_dir)
    if name.startswith(f"session_{session_id[:8]}") and name.endswith(".xlsx")
]
assert created_files, "No export file was created for unlinked session"
print(f"✅ Test 7: automatic export (unlinked) created _unlinked/{created_files[-1]}")

# Test 8: Excel export endpoint — verify test_level / invite_code columns
status, payload = server.api_export_session(session_id)
assert status == 200
assert payload["status"] == "ok"
assert os.path.exists(payload["path"])
wb = load_workbook(payload["path"])
ws = wb["session_summary"]
headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
for col_name in ["test_level", "invite_code", "TypeA_同音选错", "TypeB_拼音拼错",
                 "TypeC_反复换字", "TypeD_整词重打", "TypeE_光标跳跃修正"]:
    assert col_name in headers, f"Missing column {col_name}"
# 整段 action_log 不再塞进汇总表（Excel 单元格 32767 字符上限会静默截断）
assert "action_log_json" not in headers, "action_log_json must not be in session_summary"
print(f"✅ Test 8: export_session saved {payload['path']} with invite_code + TypeA-E columns")

# Test 8a: 绑定账户的测试 → 导出到 exports/<邀请码>/，并在 invite_code 列写出该码
bind_code = "S001"
db = server.get_db()
db.execute("INSERT INTO users (code, level) VALUES (?, 'hsk12')", (bind_code,))
uid = db.execute("SELECT id FROM users WHERE code = ?", (bind_code,)).fetchone()["id"]
db.execute("INSERT INTO user_test_links (user_id, session_id) VALUES (?, ?)",
           (uid, "test-session-with-code"))
db.commit()
db.close()

server.api_submit_trial({
    "session_id": "test-session-with-code",
    "question_id": 1,
    "participant_name": "有码用户",
    "user_language": "zh",
    "test_level": "hsk12",
    "action_log": [{"event": "stimulus_onset", "ts": 0}],
    "is_correct": 1,
    "duration_ms": 1000,
    "is_last_trial": True,
})
code_dir = os.path.join(export_dir, bind_code)
assert os.path.isdir(code_dir), "export folder should be named after invite code"
exported = [n for n in os.listdir(code_dir) if n.startswith("session_") and n.endswith(".xlsx")]
assert exported, "no export inside invite-code folder"
wb = load_workbook(os.path.join(code_dir, exported[-1]))
codes = {row[1] for row in wb["session_summary"].iter_rows(min_row=2, values_only=True)}
wb.close()
assert codes == {bind_code}, codes
print(f"✅ Test 8a: export routed to exports/{bind_code}/ and invite_code column = {bind_code}")

# Test 8b: 超长作文日志导出后不应出现被截断的单元格（Excel 单格上限 32767）
big_session = "test-session-longlog"
big_log = [{"event": "stimulus_onset", "ts": 0, "stimulus": "长作文"}]
for i in range(1500):
    big_log.append({"event": "keydown", "key": "a", "code": "KeyA", "composing": False,
                    "caretPos": i, "ts": 100 + i})
big_log.append({"event": "commit", "text": "长" * 200, "is_correct": None, "ts": 9999})
server.api_submit_trial({
    "session_id": big_session,
    "question_id": 16,
    "participant_name": "长日志",
    "user_language": "zh",
    "test_level": "hsk12",
    "action_log": big_log,
    "is_correct": -1,
    "duration_ms": 9999,
    "is_last_trial": True,
})
status, payload2 = server.api_export_session(big_session)
assert status == 200
long_wb = load_workbook(payload2["path"])
oversized = []
for sheet in long_wb.worksheets:
    for row_cells in sheet.iter_rows(values_only=True):
        for value in row_cells:
            if isinstance(value, str) and len(value) > 32000:
                oversized.append((sheet.title, len(value)))
long_wb.close()
assert not oversized, f"oversized cells would be truncated by Excel: {oversized[:3]}"
print(f"✅ Test 8b: long essay log exported without oversized cells")

# Test 9: Error handling
status, result = server.api_submit_trial({})
assert status == 400
print(f"✅ Test 9: Missing fields returns {status}")

status, result = server.api_submit_trial({
    "session_id": "test",
    "question_id": 1,
    "action_log": "not an array",
})
assert status == 400
print(f"✅ Test 9: Invalid action_log returns {status}")

print("\n🎉 All tests passed!")

shutil.rmtree(TEST_DATA_DIR, ignore_errors=True)
