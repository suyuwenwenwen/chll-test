#!/usr/bin/env python3
"""Test script — run parts from server.py via subprocess (HTTP level)."""

import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request
import urllib.error

# Ensure emoji/UTF-8 output works on Windows consoles (GBK default)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Resolve project root relative to this file (works on Linux & Windows)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# Remove old DB
db_path = os.path.join(ROOT, "data.db")
if os.path.exists(db_path):
    os.remove(db_path)

print("=" * 50)
print("Testing Backend API")
print("=" * 50)

# Test 1: Start server, check it boots
print("\n[Test 1] Server startup...")
# Use -u so the server's stdout is unbuffered and readable via the pipe
proc = subprocess.Popen(
    [sys.executable, "-u", "server.py"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    text=True, cwd=ROOT
)
time.sleep(2)

# Read initial output (works on both POSIX and Windows)
try:
    output = proc.stdout.readline()
    print(f"  Output: {output[:200]}")
except Exception as e:
    print(f"  (could not read server output: {e})")

base = "http://localhost:5000"


def fetch_json(url):
    resp = urllib.request.urlopen(url, timeout=5)
    return json.loads(resp.read())


print("\n[Test 2] GET /api/get_tasks?level=hsk12 / hsk34...")
# Poll until the server is ready (it may still be syncing questions at boot)
data = None
for attempt in range(10):
    try:
        data = fetch_json(f"{base}/api/get_tasks?level=hsk12")
        break
    except Exception:
        time.sleep(1)
if data is not None:
    print(f"  ✅ hsk12: {data['total']} tasks")
    for t in data["tasks"]:
        print(f"    [{t['question_type']}] {t['target_word']}")
    assert data["total"] == 17
    assert data["tasks"][-1]["question_type"] == "essay"
else:
    raise SystemExit("❌ /api/get_tasks?level=hsk12 never responded")

data34 = fetch_json(f"{base}/api/get_tasks?level=hsk34")
print(f"  ✅ hsk34: {data34['total']} tasks (last = {data34['tasks'][-1]['question_type']})")
assert data34["total"] == 17
assert data34["tasks"][-1]["question_type"] == "essay"

# Missing level should 400
try:
    urllib.request.urlopen(f"{base}/api/get_tasks", timeout=5)
    raise SystemExit("❌ /api/get_tasks without level should 400")
except urllib.error.HTTPError as e:
    assert e.code == 400
    print("  ✅ /api/get_tasks without level returns 400")

print("\n[Test 3] GET /api/session/init...")
data = fetch_json(f"{base}/api/session/init")
print(f"  ✅ session_id: {data['session_id'][:8]}...")

print("\n[Test 4] POST /api/submit_trial...")
try:
    body = json.dumps({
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
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/api/submit_trial",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    resp = urllib.request.urlopen(req, timeout=5)
    data = json.loads(resp.read())
    print(f"  ✅ status: {data.get('status')}")
except Exception as e:
    print(f"  ❌ {e}")

print("\n[Test 5] Static file serving...")
for path in ["/", "/static/css/style.css", "/static/js/utils.js", "/static/js/app.js",
             "/img/essay/essay1_arrive.jpg", "/img/essay/essay2_order.jpg", "/img/essay/essay3_dine.jpg"]:
    try:
        resp = urllib.request.urlopen(f"{base}{path}", timeout=5)
        status = resp.status
        size = len(resp.read())
        print(f"  ✅ {path}: HTTP {status}, {size} bytes")
    except Exception as e:
        print(f"  ❌ {path}: {e}")

print("\n[Test 6] DB integrity check...")
try:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    q_count = conn.execute("SELECT COUNT(*) as c FROM questions").fetchone()["c"]
    d_count = conn.execute("SELECT COUNT(*) as c FROM experiment_data").fetchone()["c"]
    lv = conn.execute("SELECT DISTINCT level FROM questions").fetchall()
    conn.close()
    print(f"  ✅ questions: {q_count}, experiment_data: {d_count}, levels: {[r['level'] for r in lv]}")
    assert q_count == 34
    assert {"hsk12", "hsk34"} <= {r["level"] for r in lv}
except Exception as e:
    print(f"  ❌ {e}")

# Cleanup
proc.terminate()
proc.wait()
print("\n🎉 Backend tests complete!")
