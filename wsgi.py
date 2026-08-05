#!/usr/bin/env python3
"""PythonAnywhere WSGI 入口 — 复用 server.py 的路由/静态/导出/邮件逻辑。

部署步骤（PythonAnywhere）：
1. 把本项目放到 /home/<你的用户名>/chll-test/
2. 复制 local_config.example.py 为 local_config.py，填入真实值
   （ADMIN_TOKEN / SMTP_* / MAIL_TO）。local_config.py 已被 .gitignore 忽略，
   只存在服务器上，git pull 永不冲突。）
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

# ── 部署配置 ───────────────────────────────────────────────
# 推荐方式：复制 local_config.example.py 为 local_config.py 并填写真实值。
# local_config.py 被 .gitignore 忽略，只在 PythonAnywhere 上存在，pull 永不冲突。
# 若不存在（本地开发），以下 setdefault 提供占位默认值。
try:
    import local_config  # noqa: F401  —— 设置 os.environ（ADMIN_TOKEN/SMTP_*/MAIL_TO/DATA_DIR）
except ImportError:
    pass

os.environ.setdefault("ADMIN_TOKEN", "改成你的管理员口令")
os.environ.setdefault("SMTP_HOST", "smtp.qq.com")          # 发件邮箱 SMTP 服务器
os.environ.setdefault("SMTP_PORT", "465")
os.environ.setdefault("SMTP_USER", "你的发件邮箱@qq.com")
os.environ.setdefault("SMTP_PASS", "你的邮箱授权码")
os.environ.setdefault("MAIL_TO", "你的收件邮箱@qq.com")
# os.environ.setdefault("DATA_DIR", "/home/<你的用户名>/chll-test")

import server

# 首次运行建表；旧库补列；题库缺失级别时写入固定题目（不会清空已收集数据）
if not os.path.exists(server.DB_PATH):
    server.init_db()
server.migrate_schema()
server.sync_questions_to_db()


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/")
    query = environ.get("QUERY_STRING", "")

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

    status, payload = server.route(method, path, body)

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
        start_response("%d OK" % status, headers)
        return [data]

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response("%d OK" % status, [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(data))),
        ("Access-Control-Allow-Origin", "*"),
    ])
    return [data]
