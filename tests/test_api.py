#!/usr/bin/env python3
"""Test script for server API logic — no HTTP server needed."""

import json
import os
import sys

from openpyxl import load_workbook

# Ensure emoji/UTF-8 output works on Windows consoles (GBK default)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import from server module
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location(
    "server", os.path.join(ROOT, "server.py")
)
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)

# Reset DB for testing
if os.path.exists(server.DB_PATH):
    os.remove(server.DB_PATH)

# Test 1: Init DB
server.init_db()
print("✅ Test 1: init_db() passed")

# Test 2: Load questions from disk
questions = server.load_questions_from_disk()
print(f"✅ Test 2: Loaded {len(questions)} questions from disk")
assert len(questions) > 0, "No questions loaded!"

# Check each type has expected count
type_counts = {}
for q in questions:
    t = q.get("question_type", "unknown")
    type_counts[t] = type_counts.get(t, 0) + 1

expected = {
    "selection_radical": 2,
    "pinyin_input": 6,
    "selection_phonetic": 2,
    "selection_context": 2,
    "selection_graphic": 2,
    # "essay": 1,  # 作文题暂未启用
}
for t, exp in expected.items():
    actual = type_counts.get(t, 0)
    status = "✅" if actual == exp else "❌"
    print(f"  {status} {t}: {actual} (expected {exp})")

# Test 3: Sync to DB
server.sync_questions_to_db()
db = server.get_db()
count = db.execute("SELECT COUNT(*) as c FROM questions").fetchone()["c"]
db.close()
assert count == len(questions), f"DB has {count}, expected {len(questions)}"
print(f"✅ Test 3: Synced {count} questions to DB")

# Test 4: API get_tasks
status, result = server.api_get_tasks()
assert status == 200
assert result["total"] == len(questions)
print(f"✅ Test 4: api_get_tasks returns {result['total']} tasks")

# Verify fixed task order (no random within-type shuffling)
expected_sequence = [
    (q.get("question_type"), q.get("target_word", ""), q.get("stimulus_context", ""))
    for q in questions
]
actual_sequence = [
    (task.get("question_type"), task.get("target_word", ""), task.get("stimulus_context", ""))
    for task in result["tasks"]
]
assert actual_sequence == expected_sequence
print("✅ Test 4: task order follows the fixed predefined sequence")

# Verify task structure
task = result["tasks"][0]
assert "id" in task
assert "question_type" in task
assert "target_word" in task
assert "stimulus_context" in task
assert "prompt_i18n" in task
assert "data_json" in task
print(f"  Task fields: {list(task.keys())}")
print(f"  First task: [{task['question_type']}] {task['target_word']}")

# Verify last task is T5 (essay disabled for now)
last = result["tasks"][-1]
assert last["question_type"] == "selection_graphic", f"Last task is {last['question_type']}, expected selection_graphic"
print(f"  Last task is selection_graphic: ✅")

# Test 5: API session_init
status, result = server.api_session_init()
assert status == 200
assert "session_id" in result
print(f"✅ Test 5: api_session_init returns session_id: {result['session_id'][:8]}...")

# Test 6: API submit_trial
status, result = server.api_submit_trial({
    "session_id": "test-session-001",
    "question_id": 1,
    "participant_name": "测试用户",
    "user_language": "zh",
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
print(f"  Stored: is_correct={row['is_correct']}, duration={row['duration_ms']}ms")
print(f"  Action log events: {[e['event'] for e in log]}")

# Test 7: auto-export on final trial
session_id = "test-session-auto-export"
status, result = server.api_submit_trial({
    "session_id": session_id,
    "question_id": 1,
    "participant_name": "自动导出用户",
    "user_language": "zh",
    "action_log": [{"event": "stimulus_onset", "ts": 0}],
    "is_correct": 1,
    "duration_ms": 1000,
    "is_last_trial": True,
})
assert status == 201
export_dir = os.path.join(ROOT, "exports")
os.makedirs(export_dir, exist_ok=True)
server.api_submit_trial({
    "session_id": session_id,
    "question_id": 2,
    "participant_name": "自动导出用户",
    "user_language": "zh",
    "action_log": [{"event": "stimulus_onset", "ts": 0}],
    "is_correct": 0,
    "duration_ms": 1200,
    "is_last_trial": True,
})
created_files = [
    name for name in os.listdir(export_dir)
    if name.startswith(f"session_{session_id[:8]}") and name.endswith(".xlsx")
]
assert created_files, "No export file was created"
print(f"✅ Test 7: automatic export created {created_files[-1]}")

# Test 8: Excel export endpoint
status, payload = server.api_export_session(session_id)
assert status == 200
assert payload["status"] == "ok"
assert os.path.exists(payload["path"])
wb = load_workbook(payload["path"])
ws = wb["session_summary"]
headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
for col_name in ["TypeA_同音选错", "TypeB_拼音拼错", "TypeC_反复换字", "TypeD_整词重打", "TypeE_光标跳跃修正"]:
    assert col_name in headers, f"Missing column {col_name}"
print(f"✅ Test 8: export_session saved {payload['path']} with TypeA-E columns")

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
