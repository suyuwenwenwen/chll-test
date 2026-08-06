#!/usr/bin/env python3
"""废弃功能存档 — 邮件推送 + 管理员下载接口。

这些代码原属于 server.py，于 2026-08-06 因项目摒弃邮件推送与管理员下载接口
而移出。如需恢复，把下方代码按注释位置放回 server.py 即可。

涉及的原位置：
1. imports（server.py 顶部）：
       import smtplib
       import zipfile
       from email.mime.application import MIMEApplication
       from email.mime.multipart import MIMEMultipart
       from email.mime.text import MIMEText
       from email.utils import formatdate
   （注意：zipfile 仅用于 api_admin_sessions；io 由导出功能使用，须保留）
2. 常量（server.py "部署配置" 区块）：
       ADMIN_TOKEN / SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASS / MAIL_TO / MAIL_FROM
3. 调用点（server.py api_submit_trial 的 is_last_trial 分支）：
       send_session_email(session_id, export_path, body.get("participant_name", ""))
4. 函数：send_session_email() 与 api_admin_sessions()
5. 路由（server.py ROUTES）：
       "/api/admin/sessions": ("GET", api_admin_sessions),
"""
import io
import os
import smtplib
import zipfile
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate

# ── 常量（原 server.py "部署配置" 区块） ───────────────────
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")        # 管理员下载接口口令
SMTP_HOST = os.environ.get("SMTP_HOST", "")            # 邮件推送：SMTP 服务器
SMTP_PORT = int(os.environ.get("SMTP_PORT", "465"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
MAIL_TO = os.environ.get("MAIL_TO", "")                # 研究者收件邮箱
MAIL_FROM = os.environ.get("MAIL_FROM", SMTP_USER)

# EXPORTS_DIR 原定义于 server.py（数据目录下的 exports 文件夹），此处复刻以便存档自包含
_EXPORTS_DIR = os.path.join(
    os.environ.get("DATA_DIR", os.path.dirname(os.path.abspath(__file__))), "exports"
)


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

    if not os.path.isdir(_EXPORTS_DIR):
        return 404, {"error": "no exports yet"}

    files = sorted(
        name for name in os.listdir(_EXPORTS_DIR)
        if name.endswith(".xlsx") and name.startswith("session_")
    )
    if not files:
        return 404, {"error": "no exports yet"}

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in files:
            zf.write(os.path.join(_EXPORTS_DIR, name), name)
    return 200, ("application/zip", buf.getvalue(), "all_sessions.zip")


# ── 恢复时参考 ────────────────────────────────────────────
# api_submit_trial 中 is_last_trial 分支原样（在 save_session_export 之后）：
#
#     if is_last_trial:
#         try:
#             export_path = save_session_export(session_id)
#             print(f"[export] {export_path}")
#             send_session_email(session_id, export_path, body.get("participant_name", ""))
#         except Exception as exc:
#             print(f"[export] failed: {exc}")
#
# ROUTES 中原行：
#     "/api/admin/sessions":   ("GET",  api_admin_sessions),
