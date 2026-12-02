#!/usr/bin/env python3
"""邀请码账户系统测试（无密码登录、Cookie 会话、绑定正式测试）。

使用独立临时 DATA_DIR，不会动项目根目录的 data.db。
"""
import importlib.util
import os
import shutil
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DIR = tempfile.mkdtemp(prefix="chll_auth_")
os.environ["DATA_DIR"] = TEST_DIR

spec = importlib.util.spec_from_file_location("server", os.path.join(ROOT, "server.py"))
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)

assert server.DB_PATH.startswith(TEST_DIR), "auth tests must not touch the real data.db"

CODE_A = "ABCD2345"
CODE_B = "WXYZ6789"


def ctx(cookie="", ip="10.0.0.1", scheme="http"):
    server.set_request_context(cookie=cookie, ip=ip, scheme=scheme, user_agent="pytest")


def unpack(result):
    if len(result) == 3:
        return result
    status, payload = result
    return status, payload, []


def set_cookie_token(headers):
    for key, value in headers:
        if key.lower() == "set-cookie":
            return value.split(";", 1)[0]
    return ""


def raw_set_cookie(headers):
    for key, value in headers:
        if key.lower() == "set-cookie":
            return value
    return ""


def reset():
    server._login_failures.clear()


# ── 准备：建表 + 两个邀请码 ──────────────────────────────
server.init_db()
db = server.get_db()
for code in (CODE_A, CODE_B):
    db.execute("INSERT INTO users (code, level) VALUES (?, 'hsk12')", (code,))
db.commit()
db.close()
print(f"✅ 准备：2 个邀请码（{CODE_A} / {CODE_B}），数据目录 {TEST_DIR}")

# ── 1. 无效邀请码 ───────────────────────────────────────
reset(); ctx()
status, payload, headers = unpack(server.api_auth_code({"code": "ZZZZ9999"}))
assert status == 400 and payload["error"] == "invalid_code", (status, payload)
assert not headers, "失败时不应下发 Cookie"
print("✅ 1. 无效邀请码返回 400，不下发 Cookie")

# ── 2. 长度不对 ─────────────────────────────────────────
reset(); ctx(ip="10.0.0.2")
status, payload, _ = unpack(server.api_auth_code({"code": "ABC"}))
assert status == 400 and payload["error"] == "invalid_code"
print("✅ 2. 长度不对的邀请码被拒绝")

# ── 3. 正常登录 + 绑定测试会话 ───────────────────────────
reset(); ctx(ip="10.0.0.3")
status, payload, headers = unpack(server.api_auth_code({
    "code": "abcd-2345",              # 小写 + 连字符应被规范化
    "session_id": "sess-test-1",
    "display_name": "小明",
}))
assert status == 200, (status, payload)
cookie = set_cookie_token(headers)
assert cookie.startswith(server.SESSION_COOKIE + "="), cookie
assert payload["linked"] is True
assert payload["user"]["display_name"] == "小明"
assert payload["user"]["code"] == CODE_A
assert len(payload["tests"]) == 1 and payload["tests"][0]["session_id"] == "sess-test-1"
print(f"✅ 3. 邀请码登录成功（大小写/连字符已规范化），已绑定 sess-test-1")

# ── 3b. 自定义短码（如 S001）也能登录 ───────────────────
reset(); ctx(ip="10.0.0.31")
db = server.get_db()
db.execute("INSERT INTO users (code, level) VALUES ('S001', 'hsk12')")
db.commit()
db.close()
status, payload, _ = unpack(server.api_auth_code({"code": "s-001"}))
assert status == 200 and payload["user"]["code"] == "S001", (status, payload)
print("✅ 3b. 自定义短码 S001 可正常登录（3–16 位均可）")

# ── 4. /api/auth/me ────────────────────────────────────
ctx(cookie=cookie, ip="10.0.0.3")
status, payload, _ = unpack(server.api_auth_me())
assert status == 200 and payload["user"]["display_name"] == "小明"
ctx(cookie="", ip="10.0.0.3")
status, payload, _ = unpack(server.api_auth_me())
assert status == 401
print("✅ 4. 带 Cookie 能取到账户；无 Cookie 返回 401")

# ── 5. 绑定会话的成绩汇总 ───────────────────────────────
for qid, correct in ((1, 1), (2, 0)):
    server.api_submit_trial({
        "session_id": "sess-test-1",
        "question_id": qid,
        "participant_name": "小明",
        "user_language": "zh",
        "test_level": "hsk12",
        "action_log": [{"event": "stimulus_onset", "ts": 0}],
        "is_correct": correct,
        "duration_ms": 1200,
    })
ctx(cookie=cookie, ip="10.0.0.3")
status, payload, _ = unpack(server.api_auth_me())
test = payload["tests"][0]
assert test["answered"] == 2 and test["correct"] == 1, test
print(f"✅ 5. 账户页汇总正确：完成 {test['answered']} 题，答对 {test['correct']} 题")

# ── 6. 已登录时提交新测试 → 自动绑定（前测/后测） ────────
status, payload, _ = unpack(server.api_auth_code({"code": CODE_B}))
ctx(cookie=cookie, ip="10.0.0.3")
server.api_submit_trial({
    "session_id": "sess-test-2",
    "question_id": 3,
    "participant_name": "小明",
    "user_language": "zh",
    "test_level": "hsk12",
    "action_log": [{"event": "stimulus_onset", "ts": 0}],
    "is_correct": 1,
    "duration_ms": 900,
})
status, payload, _ = unpack(server.api_auth_me())
sessions = {t["session_id"] for t in payload["tests"]}
assert sessions == {"sess-test-1", "sess-test-2"}, sessions
print("✅ 6. 已登录状态下提交新测试会自动绑定到账户")

# ── 7. 显式绑定接口 + 幂等 ──────────────────────────────
status, payload, _ = unpack(server.api_auth_link({"session_id": "sess-test-1"}))
assert status == 200 and payload["linked"] is False, "重复绑定应为幂等"
status, payload, _ = unpack(server.api_auth_link({"session_id": "sess-test-3"}))
assert status == 200 and payload["linked"] is True
print("✅ 7. /api/auth/link 可绑定新会话，重复绑定幂等")

# ── 8. 修改昵称 ─────────────────────────────────────────
ctx(cookie=cookie, ip="10.0.0.3")
status, payload, _ = unpack(server.api_auth_profile({"display_name": "小红"}))
assert status == 200 and payload["user"]["display_name"] == "小红"
ctx(cookie="")
status, payload, _ = unpack(server.api_auth_profile({"display_name": "x"}))
assert status == 401
print("✅ 8. 修改昵称生效；未登录时被拒绝")

# ── 9. 退出登录 ─────────────────────────────────────────
ctx(cookie=cookie, ip="10.0.0.3")
status, payload, headers = unpack(server.api_auth_logout())
assert status == 200
assert "Max-Age=0" in raw_set_cookie(headers)
status, payload, _ = unpack(server.api_auth_me())
assert status == 401, "登出后旧 Cookie 应失效"
print("✅ 9. 退出登录后会话失效，Cookie 被清除")

# ── 10. 登录限流 ────────────────────────────────────────
reset()
ctx(ip="10.9.9.9")
for _ in range(server.LOGIN_FAIL_LIMIT):
    server.api_auth_code({"code": "ZZZZ9999"})
status, payload, _ = unpack(server.api_auth_code({"code": "ZZZZ9999"}))
assert status == 429 and payload["error"] == "too_many_attempts", (status, payload)
# 正确邀请码在锁定期间也应被拦（防爆破）
status, payload, _ = unpack(server.api_auth_code({"code": CODE_A}))
assert status == 429
print(f"✅ 10. 连续失败 {server.LOGIN_FAIL_LIMIT} 次后返回 429（锁定期间正确码也被拦）")

# ── 11. 删除账户清理 ────────────────────────────────────
db = server.get_db()
uid = db.execute("SELECT id FROM users WHERE code = ?", (CODE_A,)).fetchone()["id"]
db.close()
server.delete_user(uid)
db = server.get_db()
left_sessions = db.execute("SELECT COUNT(*) c FROM auth_sessions WHERE user_id = ?", (uid,)).fetchone()["c"]
left_links = db.execute("SELECT COUNT(*) c FROM user_test_links WHERE user_id = ?", (uid,)).fetchone()["c"]
left_user = db.execute("SELECT COUNT(*) c FROM users WHERE id = ?", (uid,)).fetchone()["c"]
left_tests = db.execute("SELECT COUNT(*) c FROM experiment_data WHERE session_id LIKE 'sess-test-%'").fetchone()["c"]
db.close()
assert left_sessions == 0 and left_links == 0 and left_user == 0
assert left_tests == 3, "删除账户不应删除正式测试数据（论文数据保留）"
print("✅ 11. 删除账户会清理会话/绑定/账户本身，但保留正式测试数据")

print("\n🎉 账户系统测试全部通过")

shutil.rmtree(TEST_DIR, ignore_errors=True)
