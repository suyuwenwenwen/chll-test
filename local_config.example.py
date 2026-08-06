#!/usr/bin/env python3
"""local_config.example.py — 部署配置示例。

用法（PythonAnywhere 服务器上）：
    cp local_config.example.py local_config.py
    nano local_config.py        # 填入你的真实值

说明：
    local_config.py 已被 .gitignore 忽略，不会进入 git，
    只存在于服务器上，因此 git pull 永远不会与此文件冲突。

    wsgi.py 会先尝试 import local_config（本文件设置的 os.environ 生效），
    再对未设置的环境变量补默认值，所以就算漏填某项也不会崩溃。
"""
import os

# 管理员口令（导出/管理接口用）
os.environ["ADMIN_TOKEN"] = "改成你的管理员口令"

# 发件邮箱 SMTP 配置（用于把 Excel 导出结果邮件发给自己）
os.environ["SMTP_HOST"] = "smtp.qq.com"          # 发件邮箱 SMTP 服务器
os.environ["SMTP_PORT"] = "465"
os.environ["SMTP_USER"] = "你的发件邮箱@qq.com"
os.environ["SMTP_PASS"] = "你的邮箱授权码"
os.environ["MAIL_TO"] = "你的收件邮箱@qq.com"

# 可选：数据目录（默认与 wsgi.py 同级）
# os.environ["DATA_DIR"] = "/home/<你的用户名>/chll-test"
