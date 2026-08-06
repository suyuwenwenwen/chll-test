#!/usr/bin/env python3
"""local_config.example.py — 部署配置示例（可选）。

当前已摒弃邮件推送与管理员下载接口，**无需填写任何配置**。
server.py 检测到相关环境变量为空时自动跳过（邮件不发送、管理接口返回 403）。

如需将来重新启用，取消注释并填写对应项即可：
    os.environ["ADMIN_TOKEN"] = "你的口令"          # 管理员下载接口口令
    os.environ["SMTP_HOST"]   = "smtp.qq.com"        # 发件邮箱 SMTP 服务器
    os.environ["SMTP_PORT"]   = "465"
    os.environ["SMTP_USER"]   = "你的发件邮箱@qq.com"
    os.environ["SMTP_PASS"]   = "你的邮箱授权码"
    os.environ["MAIL_TO"]     = "你的收件邮箱@qq.com"

说明：
    local_config.py 已被 .gitignore 忽略，不会进入 git，只存在于服务器上，
    因此 git pull 永远不会与此文件冲突。wsgi.py 先尝试 import local_config，
    再对未设置的环境变量补默认值；本项目已弃用邮件/管理接口，默认值均为空。
"""

