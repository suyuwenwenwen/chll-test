# 账户系统与个性化练习 — 框架规划（v2，已按你的决定修订）

> 状态：**账户部分已于 2026-11-30 实现**（邀请码登录 / 绑定测试 / 我的账户）；个性化练习待做
> 更新：2026-11-30（v2：邀请码登录 + 绑定正式测试 + 练习数据进论文）
> 关联：`server.py`、`schema.sql`、`static/js/*`、`PROJECT_OVERVIEW.md`

---

## 0. 一句话概括

被试拿一个**邀请码**就能登录（不用注册、不用密码），登录后系统**读取他刚才那场正式测试的成绩**，
自动找出弱项，生成一套针对性的练习；练习数据入库，可用于论文的「测试 → 练习 → 复测」追踪。

---

## 1. 已确认的决策

| # | 问题 | 决定 | 对设计的影响 |
|---|---|---|---|
| 1 | 练习题库规模 | 后续再扩充，本期用现有 34 题 | 同一题可反复练，靠掌握度避免"刷同一题"；轮换靠掌握度而非题量 |
| 2 | 练习数据进论文 | 是，需要跟进 | `practice_attempts` 必须可导出；账户与测试绑定后能算"练前/练后" |
| 3 | 与正式测试绑定 | 是，基于测试结果做定制练习 | 新增 `user_test_links`；练习计划由该场测试的弱项生成 |
| 4 | 注册方式 | **邀请码即账号**，无密码、无注册 | 去掉密码/邮箱/scrypt；码由研究者发放 |
| 5 | 服务端判分 | 练习模式必须服务端判分；正式测试暂不动 | 练习提交只传"选了什么/打了什么"，对错由服务器判 |
| 6 | 部署资源担心 | 已消除 | 无密码 → 无 scrypt；只剩一次 sha256 + 一次 SQLite 查询 |

**第 4 点带来的最大简化**：没有密码，就没有密码泄露、找回、加密开销这一整类问题。
邀请码就是一个"一次性发放、可长期使用"的登录凭证。

---

## 2. 系统边界（数据必须分开）

| | 正式测试（现有，不改流程） | 练习（新增） |
|---|---|---|
| 身份 | 匿名 `session_id` + 姓名/昵称 | 邀请码对应的 `user_id` |
| 入口 | 语言 → 姓名 → 级别 → 17 题 | 语言页「输入邀请码」或测试结束时 |
| 顺序 | 固定 15 客观 + 2 作文 | 按测试弱项定制 |
| 反馈 | 只判对错 | 对错 + 正确答案 + 弱项说明 |
| 落库 | `experiment_data`（**不改结构**） | `practice_attempts` / `practice_mastery` |
| 判分 | 前端算好再提交（现状） | **服务端判分** |
| 导出 | 每场自动 xlsx | 研究者用命令行工具导出 |

绑定关系放在独立的 `user_test_links` 表里，`experiment_data` 一行都不加，保证论文主数据表结构稳定。

---

## 3. 登录与绑定流程（邀请码只有一种凭证）

### 3.1 邀请码格式
- 8 位，字符集 `ABCDEFGHJKLMNPQRSTUVWXYZ23456789`（去掉 I/O/0/1，避免手抄错）
- 约 `32^8 ≈ 1.1×10^12` 组合；配合限流，猜中不现实
- 输入时自动大写、忽略空格与连字符（`abcd-2345` = `ABCD2345`）

### 3.2 研究者发码
```bash
python tools/make_invite_codes.py --count 30 --level hsk12 --out codes_hsk12.txt
# 生成 30 个码，逐行写文件；同时写入 users 表（code 唯一）
```
发放方式由你决定（纸质小条 / 群里发 / 写进知情同意书）。

### 3.3 被试侧的流程（v2：登录是必经的一步）

```text
语言选择页
   ↓ 选语言 + ✅
邀请码页（界面已切换成被试所选语言）
   ↓ 输入 8 位邀请码
我的账户（账户是"家"）
   ├─ 开始测试 → 测试说明 → 选级别 → 17 题 → 答谢页 → 回到我的账户
   ├─ 练习（占位，即将开放）
   ├─ 修改昵称
   └─ 退出登录
```

- 未登录直接打开站点：先选语言，再进邀请码页；**没有"跳过"入口**（每名被试都应持有研究者发放的码）
- 已登录（Cookie 有效）再打开：仍需先选语言（保证界面语言正确），✅ 之后直接进账户
- 码无效 → 提示「邀请码无效，请检查后重试」；同一 IP 连续失败会限流
- 首次使用某个码时没有昵称：账户页提示先设置昵称，并暂时禁用「开始测试」（测试结果要记在名字下）
- 每次从账户「开始测试」都会申请新的 `session_id`，并自动绑定到该账户，避免多场测试互相覆盖
- 所有提示都在被试选定的语言里，不存在"看不懂的中文入口"

### 3.4 一场测试对应一个账户，一个账户可有多场测试
`user_test_links(user_id, session_id)` 是多对多。这样将来做「前测 → 练习 → 后测」时，
同一账户可以挂两场测试；练习默认用**最新一场**的成绩生成计划。

---

## 4. 数据模型（新增 5 张表，不动 experiment_data）

```sql
-- 账户 = 一个邀请码（研究者预先生成）
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    code          TEXT NOT NULL UNIQUE,          -- 邀请码，同时是登录凭证
    display_name  TEXT NOT NULL DEFAULT '',
    level         TEXT NOT NULL DEFAULT 'hsk12', -- 初始练习级别（可被最新测试覆盖）
    role          TEXT NOT NULL DEFAULT 'learner',-- learner / researcher
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    activated_at  TEXT,                          -- 首次登录时间
    last_login_at TEXT
);

-- 账户 ↔ 正式测试会话（多对多，支持前测/后测）
CREATE TABLE IF NOT EXISTS user_test_links (
    user_id    INTEGER NOT NULL,
    session_id TEXT NOT NULL,
    linked_at  TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, session_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 登录会话（Cookie 里放 token，库里只存 token 的 sha256）
CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL,                    -- 90 天
    user_agent TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 每次练习作答（独立于 experiment_data）
CREATE TABLE IF NOT EXISTS practice_attempts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    question_uid  TEXT NOT NULL,                 -- 题库 JSON 的稳定 id，如 sr_hsk12_001
    question_type TEXT NOT NULL,
    level         TEXT NOT NULL,
    user_answer   TEXT NOT NULL,                 -- 选的选项 label 或输入文本（作文为全文）
    is_correct    INTEGER NOT NULL DEFAULT 0,    -- 服务端判定；作文 -1
    duration_ms   INTEGER NOT NULL DEFAULT 0,    -- 取作答事件时刻（与正式测试口径一致）
    action_log    TEXT NOT NULL,                 -- 复用 logger.js 的行为日志
    submitted_at  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 单题掌握度（抽题与推荐直接读它）
CREATE TABLE IF NOT EXISTS practice_mastery (
    user_id      INTEGER NOT NULL,
    question_uid TEXT NOT NULL,
    attempts     INTEGER NOT NULL DEFAULT 0,
    corrects     INTEGER NOT NULL DEFAULT 0,
    streak       INTEGER NOT NULL DEFAULT 0,
    box          INTEGER NOT NULL DEFAULT 1,     -- Leitner 1..5
    last_seen_at TEXT,
    next_due_at  TEXT,
    PRIMARY KEY (user_id, question_uid),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 给 questions 补稳定 uid（从 JSON 同步），练习长期引用它而不是自增 id
ALTER TABLE questions ADD COLUMN uid TEXT;   -- 迁移时幂等添加，并加唯一索引
```

> 说明：`practice_attempts.user_answer` 存原始作答，判分与复核都靠它；
> `is_correct` 只由服务端写，前端传的任何"对错"字段一律忽略。

---

## 5. 个性化练习：怎么"基于测试"定制

### 5.1 弱项画像（每次生成计划时现算，不存表）
从绑定测试的 `experiment_data` 计算：
- 分题型正确率（5 类客观题）
- 分题型中位反应时（用 `duration_ms`）
- 修改行为分布（Type A–E）
- 作文总字数（若有）

### 5.2 练习计划（10 题一组）
| 配额 | 内容 | 依据 |
|---|---|---|
| 4 题 | 最弱题型 | 正确率最低（并列时看谁更慢） |
| 3 题 | 次弱题型 | 同上 |
| 2 题 | 错题复习 | 该场测试里做错的同类型题，或 `next_due_at` 到期的题 |
| 1 题 | 新题/轮换 | 尚未练过的题，保证题型覆盖 |

- 没有绑定测试的账户：5 类客观题各 2 题的均衡计划，并在页面提示"完成测试后可定制"。
- 练习页顶部显示一句画像，例如：
  「你的测试结果：形近字 1/3（最弱）、拼音 2/3、语境词 3/3。今天先练形近字和拼音。」

### 5.3 掌握度更新（Leitner）
- 答对：`corrects+1, streak+1, box=min(5,box+1)`，`next_due_at = now + [1,3,7,21,45][box-1] 天`
- 答错：`attempts+1, streak=0, box=max(1,box-1)`，`next_due_at = now`
- `attempts` 每次都 +1（答对也要加，否则正确率分母不对）

---

## 6. API 草案

### 认证（邀请码）
| 方法 | 路径 | 请求 | 响应 |
|---|---|---|---|
| POST | `/api/auth/code` | `{code, session_id?, display_name?}` | `{user, linked:bool}` + Set-Cookie |
| GET | `/api/auth/me` | — | `{user, has_test, profile}`，未登录 401 |
| POST | `/api/auth/logout` | — | `{status:"ok"}` + 清 Cookie |
| POST | `/api/auth/link` | `{session_id}`（已登录时绑定一场新测试） | `{status:"ok"}` |

### 练习
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/practice/plan` | 返回 10 题（**不含 `is_target`**）+ 弱项画像 + 计划说明 |
| POST | `/api/practice/submit` | `{question_uid, user_answer, action_log, duration_ms}`，服务端判分并更新掌握度 |
| GET | `/api/practice/progress` | 分题型正确率、累计题量、已掌握题数、最近 7 天 |
| GET | `/api/practice/wrongbook` | 错题列表（含正确答案，练习场景可公开） |

### 判分规则（服务端）
- 选择题：按 `options[].is_target` 找目标选项，比较 `label`；
- 拼音题：去空白后与 `target_word` 精确比较（与现有口径一致）；
- 作文：`is_correct = -1`，另记字数与用时。

> 正式测试的 `/api/get_tasks` 仍会带 `is_target`（现状不改）；练习接口单独裁剪。

### 响应头
现在 `route()` 只返回 `(status, payload)`，没有自定义响应头的通道。
需要允许 `(status, payload, headers)` 以支持 `Set-Cookie`，`wsgi.py` 与 `Handler` 同步支持。
这是整个改造里唯一的"框架级"改动。

---

## 7. 前端结构

### 新增屏幕
```
scr-login      输入邀请码（一个输入框 + 一个按钮，无密码无注册）
scr-practice   练习答题（复用选择题/拼音渲染，反馈更丰富）
scr-progress   我的进步（弱项画像 + 分题型条 + 错题本入口）
```

### 入口
- 语言页底部小字链接：「已有邀请码？进入练习」（不干扰正式测试被试）
- 欢迎页姓名下方：折叠的「（选填）邀请码」一行
- 答谢页：若本次未填码，显示「用邀请码开通练习」入口

### 新增/改动文件
| 文件 | 职责 |
|---|---|
| `static/js/auth.js`（新） | 邀请码登录、`/api/auth/me`、登出、绑定 |
| `static/js/practice.js`（新） | 计划获取、练习渲染、提交、进步页 |
| `static/js/question-engine.js` | 抽一个 `renderPracticeItem()`，复用现有渲染但走练习反馈 |
| `static/js/i18n.js` | 新增约 15 个 key × 5 语言 |
| `static/index.html` / `style.css` | 三个新屏幕与样式 |

---

## 8. 论文衔接（"需要跟进论文"）

### 8.1 可用的研究设计
```
T1 正式测试（现有 17 题） → 2~4 周定向练习 → T2 正式测试（同级别）
```
- 同一账户的两场测试通过 `user_test_links` 关联，可直接算：
  - 同一题型的正确率变化（T2 − T1）
  - 同一题型的反应时变化（中位数、去极值）
  - 修改行为（Type A–E）频次变化
  - 练习量（题数/天数）与提升幅度的关系
- 练习数据 `practice_attempts` 支持更细的过程分析（每题的日志、用时、答错后的重试行为）。

### 8.2 数据导出
- 研究者用命令行工具（在 PythonAnywhere Bash 里跑，不需要网页后台）：
  ```bash
  python tools/export_practice.py --out exports/practice.xlsx
  ```
  工作表：`users`（码、显示名、级别）、`test_links`、`attempts`（逐题）、`mastery`（掌握度快照）
- 正式测试的自动导出保持不变。

### 8.3 伦理与匿名性（重要）
绑定测试后，那场测试不再完全匿名。需要：
1. 知情同意书写明：邀请码会把测试与练习记录关联；数据仅用于本研究；发表时不出现可识别信息。
2. 数据库只存邀请码与昵称，不存真实姓名（请被试填昵称/代号）。
3. 论文中报告为编号（code 的后 4 位或重新编号），不出现原始码。
4. 提供删除权：`tools/delete_user.py --code XXXX` 级联删除该账户全部数据。

---

## 9. 安全与运维

| 项 | 做法 |
|---|---|
| 暴力猜码 | 同一 IP 连续失败 10 次 → 429，锁 10 分钟（进程内计数，单进程部署够用） |
| 会话 | Cookie 存随机 token；库存 sha256；HttpOnly + SameSite=Lax + Secure |
| CSRF | 写接口要求 `Content-Type: application/json` + 校验 `Origin` |
| 越权 | `user_id` 一律从会话取，不接受前端传入 |
| 日志 | 不记录邀请码全文（记后 4 位即可） |
| 备份 | `data.db` 与 `exports/` 定期下载（PythonAnywhere 文件页可打包） |
| 资源 | 无密码哈希；单次登录开销 ≈ 1 次 sha256 + 1 次索引查询，免费档无压力 |

---

## 10. 分阶段实施

### P1 — 邀请码登录 + 绑定 + 客观题练习
**已完成（2026-11-30，账户部分）**
- [x] 建表与迁移：`users` / `auth_sessions` / `user_test_links`（3 张；练习两张表待加）
- [x] `tools/make_invite_codes.py` 发码 / 查看 / 删除
- [x] 认证接口：`/api/auth/code|me|logout|link|profile`，Cookie 会话，限流
- [x] 前端：`scr-login`、`scr-account`，语言页/欢迎页/答谢页三个入口
- [x] 绑定正式测试 + 自动绑定新测试
- [x] 测试：`tests/test_auth.py`（11 项）+ HTTP 级 + 前端流程

**待做（下一阶段）**
- [ ] `practice_attempts` / `practice_mastery` 两张表 + `questions.uid`
- [ ] 练习接口：`plan / submit / progress`，服务端判分，掌握度 upsert
- [ ] 前端：`scr-practice`、`scr-progress`
- [ ] 弱项画像与 10 题计划（按 §5）
- [ ] 测试：`tests/test_practice.py`

- **验收**：研究者发 3 个码 → 被试 A 用码 1 做测试并绑定 → 练 10 题（题目按其弱项分布）→ 退出 → 用码 1 再登录，看到上次进度

### P2 — 作文练习 + 间隔复习
- 作文练习走同一套题池，统计字数/用时，不计分
- 抽题引入 `next_due_at` 到期优先
- 错题本页面

### P3 — 复测与研究者工具
- 同一账户做第二场测试（前测/后测），自动对比报告
- `tools/export_practice.py`、`tools/delete_user.py`
- 聚合统计（可选）

---

## 11. 我按默认方案处理的细节（如无异议就照此实现）

1. **邀请码入口**：登录是必经一步——选完语言就进邀请码页；信息只出现在被试所选语言里（见 §3.3）。
2. **显示名**：账户昵称；没有时账户页提示设置，并暂时禁用「开始测试」。
3. **码有效期**：不过期（论文周期内有效），账户可随时停用。
4. **一个账户多场测试**：允许；每场用新 `session_id`；练习默认用最新一场。
5. **未做测试就登录**：允许，账户页显示"还没有测试记录"，练习给均衡计划。
6. **练习是否计入正式数据**：练习表独立，论文中作为"练习过程数据"单独分析，不与 T1/T2 混算。

---

## 12. 工作量粗估（不含出题与翻译）

| 阶段 | 后端 | 前端 | 测试/工具 | 合计 |
|---|---|---|---|---|
| P1 | 1.5 天 | 1.5 天 | 1 天 | ~4 天 |
| P2 | 1 天 | 0.5 天 | 0.5 天 | ~2 天 |
| P3 | 1 天 | 1 天 | 0.5 天 | ~2.5 天 |

（空闲时间按熟悉本项目估算；实际会受你 review 与部署联调影响。）
