#!/usr/bin/env python3
"""Test script — run parts from server.py via subprocess (HTTP level).

使用独立临时 DATA_DIR 与 5055 端口：不会动项目根目录的 data.db / exports/，
也不会和本地正在跑的 5000 端口开发服务器冲突。
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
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

# 独立临时数据目录（不碰真实 data.db）
TEST_DIR = tempfile.mkdtemp(prefix="chll_backend_")
db_path = os.path.join(TEST_DIR, "data.db")
PORT = 5055
env = dict(os.environ)
env["DATA_DIR"] = TEST_DIR
env["PORT"] = str(PORT)
env["PYTHONIOENCODING"] = "utf-8"

print("=" * 50)
print("Testing Backend API")
print("=" * 50)
print(f"  temp data dir: {TEST_DIR}")

# Test 1: Start server, check it boots
print("\n[Test 1] Server startup...")
# Use -u so the server's stdout is unbuffered and readable via the pipe
proc = subprocess.Popen(
    [sys.executable, "-u", "server.py"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    text=True, cwd=ROOT, env=env
)
time.sleep(2)

# Read initial output (works on both POSIX and Windows)
try:
    output = proc.stdout.readline()
    print(f"  Output: {output[:200]}")
except Exception as e:
    print(f"  (could not read server output: {e})")

base = f"http://localhost:{PORT}"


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
             "/static/js/question-engine.js", "/static/js/logger.js", "/static/js/i18n.js",
             "/static/js/auth.js"]:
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

print("\n[Test 7] Method mismatch returns 405...")
for bad_method, bad_path in [("GET", "/api/submit_trial"), ("POST", "/api/get_tasks")]:
    try:
        req = urllib.request.Request(
            f"{base}{bad_path}",
            data=b"{}" if bad_method == "POST" else None,
            headers={"Content-Type": "application/json"},
            method=bad_method,
        )
        urllib.request.urlopen(req, timeout=5)
        raise SystemExit(f"❌ {bad_method} {bad_path} should be 405")
    except urllib.error.HTTPError as e:
        assert e.code == 405, f"{bad_method} {bad_path} returned {e.code}"
print("  ✅ wrong-method requests return 405")

print("\n[Test 8] Invite-code login over HTTP (Set-Cookie + /api/auth/me)...")
INVITE = "HTTP2345"
conn = sqlite3.connect(db_path)
conn.execute("INSERT INTO users (code, level) VALUES (?, 'hsk12')", (INVITE,))
conn.commit()
conn.close()

# 无效码 → 400
try:
    bad = urllib.request.Request(
        f"{base}/api/auth/code",
        data=json.dumps({"code": "ZZZZ9999"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    urllib.request.urlopen(bad, timeout=5)
    raise SystemExit("❌ invalid invite code should be 400")
except urllib.error.HTTPError as e:
    assert e.code == 400

# 正确码 → 200 + Set-Cookie
req = urllib.request.Request(
    f"{base}/api/auth/code",
    data=json.dumps({"code": "http-2345", "session_id": "http-sess", "display_name": "HTTP用户"}).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
resp = urllib.request.urlopen(req, timeout=5)
payload = json.loads(resp.read())
set_cookie = resp.headers.get("Set-Cookie", "")
assert payload["status"] == "ok" and payload["linked"] is True
assert "chll_token=" in set_cookie and "HttpOnly" in set_cookie
print(f"  ✅ 登录成功，Set-Cookie 含 HttpOnly 会话令牌")

cookie = set_cookie.split(";", 1)[0]
req = urllib.request.Request(f"{base}/api/auth/me", headers={"Cookie": cookie})
me = json.loads(urllib.request.urlopen(req, timeout=5).read())
assert me["user"]["display_name"] == "HTTP用户"
assert [t["session_id"] for t in me["tests"]] == ["http-sess"]

# 已登录时提交试次 → 自动绑定新会话
req = urllib.request.Request(
    f"{base}/api/submit_trial",
    data=json.dumps({
        "session_id": "http-sess-2",
        "question_id": 1,
        "participant_name": "HTTP用户",
        "user_language": "zh",
        "test_level": "hsk12",
        "action_log": [{"event": "stimulus_onset", "ts": 0}],
        "is_correct": 1,
        "duration_ms": 1000,
    }).encode("utf-8"),
    headers={"Content-Type": "application/json", "Cookie": cookie},
    method="POST",
)
urllib.request.urlopen(req, timeout=5)
req = urllib.request.Request(f"{base}/api/auth/me", headers={"Cookie": cookie})
me = json.loads(urllib.request.urlopen(req, timeout=5).read())
assert {t["session_id"] for t in me["tests"]} == {"http-sess", "http-sess-2"}
print("  ✅ 带 Cookie 提交试次会自动绑定到账户")

# 登出 → Cookie 失效
req = urllib.request.Request(f"{base}/api/auth/logout", data=b"{}",
                            headers={"Content-Type": "application/json", "Cookie": cookie}, method="POST")
urllib.request.urlopen(req, timeout=5)
try:
    req = urllib.request.Request(f"{base}/api/auth/me", headers={"Cookie": cookie})
    urllib.request.urlopen(req, timeout=5)
    raise SystemExit("❌ old cookie should be invalid after logout")
except urllib.error.HTTPError as e:
    assert e.code == 401
print("  ✅ 登出后旧 Cookie 返回 401")

# Cleanup
proc.terminate()
proc.wait()
shutil.rmtree(TEST_DIR, ignore_errors=True)
print("\n🎉 Backend tests complete!")
