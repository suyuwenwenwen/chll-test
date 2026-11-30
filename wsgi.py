#!/usr/bin/env python3
"""PythonAnywhere WSGI 入口 — 复用 server.py 的路由/静态/导出逻辑。

部署步骤（PythonAnywhere）：
1. 把本项目放到 /home/<你的用户名>/chll-test/
2. （可选）复制 local_config.example.py 为 local_config.py。
   本项目已摒弃邮件推送与管理员下载接口，**无需填写任何配置**；
   将来如需启用，在 local_config.py 中设置 ADMIN_TOKEN / SMTP_* / MAIL_TO 即可。
   local_config.py 已被 .gitignore 忽略，只存在服务器上，git pull 永不冲突。
3. Web 页新建 Web App → Manual configuration → Python 3.10
   - Source code:      /home/<你的用户名>/chll-test
   - Working directory:/home/<你的用户名>/chll-test
   - WSGI file:        /home/<你的用户名>/chll-test/wsgi.py
4. Bash 控制台：创建 venv 并安装 openpyxl（见底部注释）
5. Web 页 Virtualenv 选那个 venv，然后 Reload
"""
import json
import os
import sys
from urllib.parse import parse_qs

# 确保能找到同目录的 server.py 与 local_config.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── 部署配置（可选） ──────────────────────────────────────
# 已摒弃邮件推送与管理员下载接口：不设置环境变量即自动跳过。
# 将来如需启用，复制 local_config.example.py 为 local_config.py 并填写即可
# （该文件被 .gitignore 忽略，只在 PythonAnywhere 上存在，pull 永不冲突）。
try:
    import local_config  # noqa: F401  —— 可选的 ADMIN_TOKEN/SMTP_*/MAIL_TO/DATA_DIR
except ImportError:
    pass

# 注意：不要在此把 SMTP_PORT 设为空字符串（server.py 会 int() 转换）。
# 缺省即视为未配置，server.py 会自动跳过邮件、管理接口返回 403。
# os.environ.setdefault("DATA_DIR", "/home/<你的用户名>/chll-test")

import server

# ── 状态行（PEP 3333 要求 "code reason" 形式，错误码不能也写 OK） ──
REASON = {
    200: "OK",
    201: "Created",
    204: "No Content",
    400: "Bad Request",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    500: "Internal Server Error",
}


def _status_line(code):
    return "%d %s" % (code, REASON.get(code, "OK"))

# 首次运行建表；旧库补列与后加的 account 表（全部 IF NOT EXISTS，可重复执行）
server.init_db()
server.migrate_schema()
server.sync_questions_to_db()


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/")
    query = environ.get("QUERY_STRING", "")

    # 请求上下文：限流按 IP、Cookie 找登录态、https 时 Cookie 加 Secure
    server.set_request_context(
        ip=environ.get("REMOTE_ADDR", ""),
        scheme=environ.get("wsgi.url_scheme", "http"),
        cookie=environ.get("HTTP_COOKIE", ""),
        user_agent=environ.get("HTTP_USER_AGENT", ""),
    )

    body = {}
    if method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
            raw = environ["wsgi.input"].read(length) if length > 0 else b""
            if raw:
                body = json.loads(raw.decode("utf-8"))
        except Exception:
            start_response("400 Bad Request", [("Content-Type", "application/json; charset=utf-8")])
            return [b'{"error":"invalid json"}']
    elif method == "GET" and path.startswith("/api/"):
        qs = parse_qs(query)
        body = {k: (v[0] if len(v) == 1 else v) for k, v in qs.items()}

    result = server.route(method, path, body)
    if len(result) == 3:
        status, payload, extra_headers = result
    else:
        status, payload = result
        extra_headers = []

    if isinstance(payload, tuple):
        content_type, data = payload
        filename = None
        if len(payload) == 3:
            content_type, data, filename = payload
        headers = [
            ("Content-Type", content_type),
            ("Content-Length", str(len(data))),
            ("Cache-Control", "no-cache"),
            ("Access-Control-Allow-Origin", "*"),
        ]
        if filename:
            headers.append(("Content-Disposition", 'attachment; filename="%s"' % filename))
        headers.extend(extra_headers)
        start_response(_status_line(status), headers)
        return [data]

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(data))),
        ("Access-Control-Allow-Origin", "*"),
    ]
    headers.extend(extra_headers)
    start_response(_status_line(status), headers)
    return [data]
