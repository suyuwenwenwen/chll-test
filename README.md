# 汉字电写能力诊断系统

这是一个面向华裔继承语学习者（CHLLs）的轻量级汉字视觉检索效率测试平台。系统重点用于研究“电写时代”下拼音输入环境中的汉字识别与选字效率。

> 说明：这个文件是项目的入口说明；更详细的架构、API、测试与变更记录请查看 [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)。

## 1. 系统定位

系统包含三部分：
- 前端：基于原生 HTML/CSS/JavaScript 的单页实验界面（零依赖）
- 后端：基于 Python 标准库的 HTTP 服务与 SQLite 数据库
- 题库：由 JSON 文件驱动，按 HSK 级别分两套，支持多语种提示

核心实验流程是：
1. 选择界面语言（中 / 英 / 越 / 日 / 韩）
2. 填写姓名或编号
3. 选择测试级别：A（HSK 1-2，学习约 6 个月～1 年）或 B（HSK 3-4，约 1.5～2 年）
4. 完成 15 道客观题（形旁辨析 / 拼音输入 / 模糊音判断 / 语境选词 / 形近字辨识，各 3 题）
5. 从 5 个话题中选 2 个，各写一篇中文小作文（不限时，鼓励写得越多越好）
6. 最后一题提交后自动生成该会话的 Excel 数据

## 2. 主要题型

| 编号 | 题型 | 交互 |
|------|------|------|
| T1 | 形旁辨析 | 四选一 |
| T2 | 拼音输入 | 用系统输入法打字输入 |
| T3 | 模糊音判断 | 四选一 |
| T4 | 语境选词 | 四选一 |
| T5 | 形近字辨识 | 四选一 |
| T6 | 小作文 | 选题（5 选 2）+ 自由打字 |

每道题都记录完整行为日志：刺激呈现、按键、输入法组合事件（composition*）、输入快照、光标移动、选项预览/更改/确认、提交，以及提交前的修改行为后处理标记（Type A–E）。

## 3. 快速启动

需要 Python 3 与 `openpyxl`（见 `requirements.txt`）。

在项目根目录执行：

```bash
python server.py
```

服务启动后，打开浏览器访问：

```text
http://localhost:5000
```

首次启动时，系统会自动：
- 创建 SQLite 数据库文件（`data.db`）
- 从 `data/questions/` 加载两套题库
- UPSERT 同步到数据库（改题后重启即生效，旧实验数据保留）

## 4. 如何使用

### 4.1 进入实验
- 打开浏览器访问首页，先选择界面语言
- 随后进入邀请码页（界面已是所选语言）：输入研究者发给你的邀请码（如 `S001`）
- 进入「我的账户」，点「开始测试」→ 测试说明 → 选择级别 → 开始答题

### 4.2 答题方式
- 选择题：点击选项预览，可更改，点「确认提交」或按 Enter
- 拼音输入题：用系统输入法打字，点「确认提交」或按 Ctrl+Enter（空答案不能提交）
- 小作文：先选满 2 个话题并确定，再分别写两篇（不限时，实时统计中文字数）

### 4.3 完成后
- 显示所选语言的答谢语（不展示分数，避免反馈效应）
- 点「回到我的账户」，这场测试已自动记录在账户下
- 该会话数据自动导出到 `exports/<邀请码>/` 下（未绑定账户的放在 `exports/_unlinked/`）
  - `session_summary`：每题一行，含 `invite_code` 列
  - `action_log_detail`：每个行为事件一行

### 4.4 账户（邀请码）
研究者先发码（默认生成 S001、S002…，再次运行会自动接着编号）：

```bash
python tools/make_invite_codes.py --count 30 --out codes.txt          # S001…S030
python tools/make_invite_codes.py --prefix CHEN --width 2 --count 5   # CHEN01…CHEN05
python tools/make_invite_codes.py --count 0 --code ZS01 --code LS02   # 自定义
python tools/make_invite_codes.py --list                              # 查看使用情况
```

邀请码只能用字母和数字（3–16 位），输入时自动大写、忽略空格和连字符，所以 `zs-01` 与 `ZS01` 是同一个码。

`--level / --role` 只是账户上的默认标记（将来练习起点用），被试测试时仍然自己选 A/B 级，**不需要为 HSK1-2 和 HSK3-4 分别发码**。

被试的流程：
- 选语言 → 输邀请码 → 进入「我的账户」（无密码、无注册，登录态保留 90 天）
- 账户页显示自己的邀请码，可改昵称、查看测试记录（级别 / 完成题数 / 答对数 / 日期）、开始新测试
- 每次从账户点「开始测试」都会新开一场，并自动绑定到该账户（支持前测/后测）

个性化练习（按测试弱项定制）为下一阶段，规划见 `docs/account-practice-plan.md`。

## 5. 项目结构

```text
server.py           # 后端主程序（HTTP + SQLite + Excel 导出 + 邀请码账户）
wsgi.py             # PythonAnywhere WSGI 入口
schema.sql          # 数据库表结构
static/             # 前端页面与静态资源
data/questions/     # 题库 JSON（hsk12 / hsk34）
tests/              # 单元、集成、账户、迁移、前端流程测试
tools/              # 题库生成器、发码工具、UPSERT 验证、日志对比
exports/            # 导出的实验数据（按邀请码分文件夹）
```

## 6. 常用测试

```bash
python tests/test_api.py          # 单元测试
python tests/test_backend.py      # 集成测试（自动启停服务器，端口 5055）
python tests/test_auth.py         # 邀请码账户测试
python tests/test_migration.py    # 旧库迁移验证
python tools/verify_upsert.py     # 题库 UPSERT 回归验证
node tests/test_frontend_flow.js  # 前端流程冒烟测试
```

所有测试都写入临时数据目录，不会改动 `data.db` 与 `exports/`。

## 7. 说明

- 前端为零依赖原生实现，适合实验环境快速部署
- 后端仅依赖 Python 标准库 + `openpyxl`，便于移植与调试
- 数据以 SQLite + Excel 两种形式保存，便于后续分析
- 已知平台限制：安卓系统输入法不会把拼音写入网页，因此安卓端只能记录汉字提交结果；iOS 端可记录完整拼音轨迹（分析时需按 `platform` 字段区分）
