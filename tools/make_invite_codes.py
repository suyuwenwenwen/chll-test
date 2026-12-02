#!/usr/bin/env python3
"""邀请码管理工具 — 生成 / 查看 / 删除邀请码（邀请码即账号）。

邀请码可以自定义，也可以按「前缀 + 顺序编号」批量生成，方便对应到具体被试。

常用：
    # 生成 10 个顺序码：S001 … S010（若已有 S001-S003，会自动从 S004 接着编）
    python tools/make_invite_codes.py --count 10

    # 指定前缀与位数：CHEN01 … CHEN05
    python tools/make_invite_codes.py --prefix CHEN --width 2 --count 5

    # 完全自定义（可一次给多个）：张三用 ZS01，李四用 LS01
    python tools/make_invite_codes.py --code ZS01 --code LS01

    # 查看所有码：是否已激活、绑了几场测试、昵称
    python tools/make_invite_codes.py --list

    # 删除某个码及其账户
    python tools/make_invite_codes.py --revoke S001

规则：邀请码只能由字母和数字组成（3–16 位），输入时会自动转大写并忽略空格/连字符。

关于 --level / --role：它们只是账户上的默认标记（将来练习起点用），
被试测试时仍然自己选 A/B 级；所以不需要为 HSK1-2 和 HSK3-4 分别发码。
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import server  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def normalize(raw):
    return re.sub(r"[^A-Z0-9]", "", (raw or "").upper())


def validate(code):
    if not (server.INVITE_CODE_MIN <= len(code) <= server.INVITE_CODE_MAX):
        return f"长度需为 {server.INVITE_CODE_MIN}–{server.INVITE_CODE_MAX} 位"
    if not re.fullmatch(r"[A-Z0-9]+", code):
        return "只能包含字母和数字"
    return ""


def normalize_custom(raw):
    """自定义码：先检查原始输入，避免中文/标点被静默吞掉（空格、连字符除外）。"""
    text = (raw or "").strip()
    if re.search(r"[^A-Za-z0-9\s-]", text):
        return "", "只能包含字母、数字、空格或连字符"
    return normalize(text), ""


def next_start(db, prefix):
    """找出该前缀下已有的最大编号，返回下一个可用编号。"""
    pattern = re.compile(re.escape(prefix) + r"(\d+)$")
    max_n = 0
    for row in db.execute("SELECT code FROM users").fetchall():
        match = pattern.match(row["code"])
        if match:
            max_n = max(max_n, int(match.group(1)))
    return max_n + 1


def insert_code(db, code, level, role):
    cursor = db.execute(
        "INSERT OR IGNORE INTO users (code, level, role) VALUES (?, ?, ?)",
        (code, level, role),
    )
    return cursor.rowcount > 0


def cmd_generate(args):
    server.init_db()
    db = server.get_db()
    level = args.level or "hsk12"   # 账户默认级别（仅作记录，不影响被试测试时自选 A/B）
    role = args.role or "learner"
    created = []
    skipped = []

    # 1) 自定义码
    for raw in args.code or []:
        code, error = normalize_custom(raw)
        if not error:
            error = validate(code)
        if error:
            print(f"[跳过] {raw!r}：{error}", file=sys.stderr)
            skipped.append(raw)
            continue
        if insert_code(db, code, level, role):
            created.append(code)
        else:
            print(f"[跳过] {code}：已存在", file=sys.stderr)
            skipped.append(code)

    # 2) 顺序码
    if args.count > 0:
        start = args.start if args.start is not None else next_start(db, args.prefix)
        number = start
        made = 0
        guard = 0
        while made < args.count and guard < args.count * 20 + 100:
            guard += 1
            code = f"{args.prefix}{number:0{args.width}d}"
            number += 1
            error = validate(code)
            if error:
                print(f"[跳过] {code}：{error}", file=sys.stderr)
                continue
            if insert_code(db, code, level, role):
                created.append(code)
                made += 1

    db.commit()
    db.close()

    if not created:
        print("没有新生成邀请码。")
        return 1

    print(f"已生成 {len(created)} 个邀请码：")
    for code in created:
        print(f"   {code}")

    if args.level or args.role:
        print(f"\n账户默认：级别 {level}，角色 {role}（只是记录，被试测试时仍自己选 A/B 级）")

    if args.out:
        with open(args.out, "a", encoding="utf-8") as f:
            for code in created:
                f.write(code + "\n")
        print(f"\n已追加写入 {args.out}")

    if skipped:
        print(f"\n有 {len(skipped)} 个未生成（见上方提示）。")
    return 0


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
        return 0

    print(f"{'邀请码':<14} {'状态':<6} {'默认级别':<8} {'测试数':<5} {'昵称':<14} 首次登录 / 最近登录")
    for row in rows:
        state = "已激活" if row["activated_at"] else "未使用"
        print(f"{row['code']:<14} {state:<6} {row['level']:<7} {row['tests']:<5} "
              f"{(row['display_name'] or '-'):<14} "
              f"{row['activated_at'] or '-'} / {row['last_login_at'] or '-'}")
    return 0


def cmd_revoke(args):
    code = normalize(args.revoke)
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
    parser = argparse.ArgumentParser(
        description="邀请码（账户）管理：顺序生成 / 自定义 / 查看 / 删除",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--count", type=int, default=10, help="顺序生成多少个（默认 10；配合 --code 时可设 0）")
    parser.add_argument("--prefix", default="S", help="顺序码前缀，字母（默认 S，例：S001）")
    parser.add_argument("--start", type=int, default=None, help="起始编号（默认接着该前缀已有的最大编号）")
    parser.add_argument("--width", type=int, default=3, help="编号位数（默认 3，例：001；CHEN + 2 → CHEN01）")
    parser.add_argument("--code", action="append", help="自定义邀请码，可重复指定多个")
    parser.add_argument("--level", choices=["hsk12", "hsk34"], default=None,
                        help="账户默认级别（仅记录，不影响被试测试时自选 A/B；默认 hsk12）")
    parser.add_argument("--role", choices=["learner", "researcher"], default=None,
                        help="账户角色（默认 learner，目前仅作标记）")
    parser.add_argument("--out", default="", help="把新生成的码追加写入该文件")
    parser.add_argument("--list", action="store_true", help="列出所有邀请码")
    parser.add_argument("--revoke", default="", help="删除指定邀请码及其账户")
    args = parser.parse_args()

    if args.list:
        return cmd_list(args)
    if args.revoke:
        return cmd_revoke(args)
    if not args.code and args.count <= 0:
        parser.error("--count 必须大于 0（或使用 --code 指定自定义码）")
    return cmd_generate(args)


if __name__ == "__main__":
    sys.exit(main())
