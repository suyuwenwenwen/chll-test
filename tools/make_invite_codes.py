#!/usr/bin/env python3
"""邀请码管理工具 — 研究者用它批量生成/查看邀请码（账户）。

邀请码即账号：被试在网页上只输入 8 位码即可登录，无需注册和密码。

用法：
    python tools/make_invite_codes.py --count 30 --level hsk12 --out codes_hsk12.txt
    python tools/make_invite_codes.py --list            # 查看已生成的码与使用状态
    python tools/make_invite_codes.py --revoke ABCD2345 # 停用/删除某个码（连同其账户数据）
"""
import argparse
import os
import secrets
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import server  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 去掉易混的 I O 0 1


def generate_code():
    return "".join(secrets.choice(ALPHABET) for _ in range(server.INVITE_CODE_LEN))


def cmd_generate(args):
    server.init_db()
    db = server.get_db()
    created = []
    for _ in range(args.count):
        for _attempt in range(50):
            code = generate_code()
            cursor = db.execute(
                "INSERT OR IGNORE INTO users (code, level, role) VALUES (?, ?, ?)",
                (code, args.level, args.role),
            )
            if cursor.rowcount:
                created.append(code)
                break
        else:
            print(f"[warn] 连续 50 次未生成唯一码，已跳过 1 个", file=sys.stderr)
    db.commit()
    db.close()

    print(f"已生成 {len(created)} 个邀请码（级别 {args.level}，角色 {args.role}）：")
    for code in created:
        print("   ", code)

    if args.out:
        with open(args.out, "a", encoding="utf-8") as f:
            for code in created:
                f.write(code + "\n")
        print(f"已追加写入 {args.out}")


def cmd_list(_args):
    server.init_db()
    db = server.get_db()
    rows = db.execute(
        """SELECT u.code, u.display_name, u.level, u.role, u.activated_at, u.last_login_at,
                  (SELECT COUNT(*) FROM user_test_links l WHERE l.user_id = u.id) AS tests
           FROM users u ORDER BY u.id"""
    ).fetchall()
    db.close()
    if not rows:
        print("还没有邀请码，用 --count N 生成。")
        return
    print(f"{'邀请码':<10} {'状态':<6} {'级别':<7} {'测试数':<4} {'昵称':<12} 首次登录 / 最近登录")
    for r in rows:
        state = "已激活" if r["activated_at"] else "未使用"
        print(f"{r['code']:<10} {state:<6} {r['level']:<7} {r['tests']:<4} "
              f"{(r['display_name'] or '-'):<12} {r['activated_at'] or '-'} / {r['last_login_at'] or '-'}")


def cmd_revoke(args):
    code = server.normalize_invite_code(args.revoke)
    server.init_db()
    db = server.get_db()
    user = db.execute("SELECT * FROM users WHERE code = ?", (code,)).fetchone()
    if not user:
        db.close()
        print(f"未找到邀请码 {code}")
        return 1
    db.close()
    server.delete_user(user["id"])
    print(f"已删除邀请码 {code} 及其账户数据（登录会话、测试绑定一并清理；正式测试数据保留）。")
    return 0


def main():
    parser = argparse.ArgumentParser(description="邀请码（账户）管理")
    parser.add_argument("--count", type=int, default=10, help="生成多少个（默认 10）")
    parser.add_argument("--level", choices=["hsk12", "hsk34"], default="hsk12")
    parser.add_argument("--role", choices=["learner", "researcher"], default="learner")
    parser.add_argument("--out", default="", help="把生成的码追加写入该文件")
    parser.add_argument("--list", action="store_true", help="列出所有邀请码")
    parser.add_argument("--revoke", default="", help="删除指定邀请码及其账户")
    args = parser.parse_args()

    if args.list:
        return cmd_list(args) or 0
    if args.revoke:
        return cmd_revoke(args)
    return cmd_generate(args) or 0


if __name__ == "__main__":
    sys.exit(main())
