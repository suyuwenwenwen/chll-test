# 汉字电写能力诊断系统 — 项目总览

> **Chinese Character E-Writing Diagnostic System for Heritage Language Learners (CHLLs)**
>
> 面向华裔继承语学习者的轻量级汉字视觉检索效率测试平台。
> 聚焦「电写时代」下拼音输入环境中的汉字视觉检索效率。

---

## � 部署指南（置顶 · 每次改完代码按这个来）

**服务器在 PythonAnywhere，Bash 控制台执行（只需 2 步）：**

```bash
cd /home/suyuwenwenwen/chll-test
git status      # 若显示有未提交改动会挡住 pull，贴给我处理（一般没有）
git pull        # 拉到 GitHub main 最新版
```

然后到 **Web 页点 Reload** 即可。

**说明**
- ✅ 无需任何配置：已摒弃邮件/管理接口；`local_config.py` 被 gitignore，pull 永不冲突
- 🔄 Reload 时自动执行：建表/迁移 → `sync_questions_to_db`（UPSERT）→ 改题后题库自动同步、旧实验数据保留
- ✔️ 验证：打开 https://suyuwenwenwen.pythonanywhere.com → 选语言 → 输入名字 → 选 A/B 级别 → 17 题（客观题 + 两道自选话题作文）

**常规流程**：本地改完 → `git add -A` → `git commit -m "..."` → `git push` → 服务器 `git pull` → Web 页 Reload

---

## �📁 项目文件结构

```
ThesisProject/
├── server.py                          # 后端主程序（Python 纯标准库）
├── schema.sql                         # 数据库建表 SQL（SQLite）
├── wsgi.py                            # PythonAnywhere WSGI 入口
├── local_config.example.py            # 部署配置模板（local_config.py 被 gitignore）
├── requirements.txt                   # 依赖（openpyxl）
├── data.db                            # SQLite 运行时数据库（自动生成）
│
├── data/
│   └── questions/                     # 题目数据目录（按级别/题型 JSON 驱动）
│       ├── hsk12/<题型>/questions.json    # HSK 1-2 题库（15 客观题 + 2 作文）
│       └── hsk34/<题型>/questions.json    # HSK 3-4 题库（15 客观题 + 2 作文）
│
├── static/                            # 前端 SPA（纯 HTML/CSS/JS，零依赖）
│   ├── index.html                     # 入口 HTML（语言/邀请码/账户/说明/级别/答题/答谢）
│   ├── css/
│   │   └── style.css                  # 全局样式（响应式，中国风设计）
│   └── js/
│       ├── utils.js                   # 工具函数（DOM、API、中文检测）
│       ├── i18n.js                    # 国际化引擎（5 语种动态渲染）
│       ├── auth.js                    # 邀请码登录 / 账户状态
│       ├── logger.js                  # FlexKeyLogger：击键行为记录器
│       ├── screen-manager.js          # 屏幕切换
│       ├── question-engine.js         # 题目渲染引擎（客观题 / 作文选题池）
│       └── app.js                     # 主控制器（状态管理、流程编排、答谢页）
│
├── tools/
│   ├── build_question_banks.py        # 题库生成器（JSON 驱动，可整体重构重跑）
│   ├── compare_logs.py                # iOS/安卓日志对比分析脚本
│   ├── make_invite_codes.py           # 邀请码（账户）生成 / 查看 / 删除
│   └── verify_upsert.py               # 题库 UPSERT 回归验证脚本
│
├── docs/
│   └── account-practice-plan.md       # 账户系统 + 个性化练习 框架规划（账户已实现，练习待做）
│
├── deprecated/                        # 废弃代码/资源存档
│   ├── mail_and_admin.py              # 邮件推送 + 管理员下载接口（已弃用）
│   └── essay-images/                  # 看图写话 3 张图片（已弃用）
│
└── tests/
    ├── test_api.py                    # API 单元测试（直接调用 server.py 函数）
    ├── test_backend.py                # HTTP 集成测试（启动服务器、真实请求）
    ├── test_auth.py                   # 邀请码账户测试（登录/绑定/限流/登出）
    ├── test_migration.py              # 旧库迁移 + 题库同步验证
    └── test_frontend_flow.js          # 前端流程冒烟测试（Node + 最小 DOM 桩）
```

---

## 🏗️ 架构设计

```
┌─────────────────────────────────────────────────────────┐
│                    浏览器 (SPA)                          │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────┐    │
│  │ i18n.js  │  │ logger.js│  │ question-engine.js │    │
│  │ 多语种   │  │ 行为记录 │  │ 题目渲染引擎        │    │
│  └──────────┘  └──────────┘  └────────────────────┘    │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────┐    │
│  │ utils.js │  │ screen   │  │ app.js              │    │
│  │ 工具库   │  │ manager  │  │ 主控制器 & 流程编排  │    │
│  └──────────┘  └──────────┘  └────────────────────┘    │
│                        ↕ HTTP (JSON)                    │
├─────────────────────────────────────────────────────────┤
│                Python HTTP Server (纯标准库)             │
│  ┌──────────────────────────────────────────────────┐  │
│  │  server.py — http.server + sqlite3 + json        │  │
│  │  GET  /api/get_tasks      → 获取全部题目          │  │
│  │  GET  /api/session/init   → 生成 UUID session    │  │
│  │  POST /api/submit_trial   → 提交单题行为数据      │  │
│  │  GET  /*                  → 静态文件服务           │  │
│  └──────────────────────────────────────────────────┘  │
│                        ↕                                │
│              ┌─────────────────┐                        │
│              │  SQLite (data.db)                       │
│              │  ├── questions  (题目表)                 │
│              │  └── experiment_data (实验数据表)        │
│              └─────────────────┘                        │
└─────────────────────────────────────────────────────────┘
```

### 关键设计决策

| 决策 | 说明 |
|------|------|
| **纯标准库后端** | 零外部依赖，仅用 `http.server` + `sqlite3` + `json` |
| **JSON 文件驱动题目** | 题目存于 `data/questions/<type>/questions.json`，启动时自动同步到数据库 |
| **题后批量提交** | 打字期间前端纯离线（零网络 I/O），选字完成后一次性 POST actionLog |
| **`performance.now()` 计时** | 毫秒级精度打时间戳，不受网络抖动污染；`duration_ms` 取**作答事件**时刻（不含看反馈时间） |
| **SPA 多屏架构** | 语言选择 → 邀请码登录 → 我的账户 →（开始测试）→ 测试说明 → 级别选择 → 答题页 → 答谢页 → 回到我的账户（单页应用，无刷新） |
| **题间过渡** | 作答后显示对错反馈，点「下一题」直接进入下一题（无注视点遮罩） |
| **邀请码即账号** | 选完语言后只输入邀请码（3–16 位，可自定义顺序编号，如 S001）即可进入自己的账户，无密码、无注册；登录态用 HttpOnly Cookie 会话维持 |
| **账户为家** | 登录后所有测试与（后续）练习都在该账户下进行；每场测试自动绑定到账户 |

---

## 🧩 功能清单

### 1. 多语种支持（i18n）
- **语言**：中文（zh）、英语（en）、越南语（vi）、日语（ja）、韩语（ko）
- **机制**：前端 `i18n.js` 通过 `[data-i18n]` 属性 + `DICT` 字典动态渲染所有 UI 文本
- **题目内容**：引导语多语种（JSON 字段 `prompt_i18n`），例句/候选字仅中文，无需翻译

### 2. 六种题型

| 编号 | 题型标识 | 中文名称 | 交互方式 | 测什么 |
|------|----------|----------|----------|--------|
| T1 | `selection_radical` | 形旁辨析 | 四选一选择题 | 形旁语义映射（如"请/清/情/晴"） |
| T2 | `pinyin_input` | 拼音输入 | 键盘打字输入 | 拼音→汉字转换能力，含模糊音陷阱 |
| T3 | `selection_phonetic` | 模糊音判断 | 四选一选择题 | 平翘舌/前后鼻音/声调辨别 |
| T4 | `selection_context` | 语境选词 | 四选一选择题 | 同音字语境辨析（的/地/得） |
| T5 | `selection_graphic` | 形近字辨识 | 四选一选择题 | 形近字视觉辨别（买/卖、银/很） |
| T6 | `essay` | 小作文 | 选题（5 选 2）+ 键盘自由打字 | 综合输出能力（两篇；不限时、无字数下限） |

### 3. 选择题交互
- 选项 Fisher-Yates 随机打乱（A/B/C/D 标签固定）
- 点击预览（高亮）→ 可更改 → 确认提交
- 支持 Enter 键快捷确认
- 确认后显示对错反馈 + 正确答案

### 4. 拼音输入交互（T2）
- 支持显示/隐藏拼音提示
- 支持「模糊音陷阱」模式（如只给语境和拼音提示，被试需自行判断声调/前后鼻音）
- 实时追踪已输入汉字（character tracker）
- Ctrl+Enter 或按钮确认提交

### 5. 小作文（T6）
- **选题池**：每级 2 道作文，共用 5 个开放话题（🌤️我的周末 / 🍜我最喜欢的食物 / 👨‍👩‍👧我的家人 / 🐶如果我能养一只宠物 / ✈️我最想去的地方）；被试一次选满 2 个再确定，第 1 篇写第 1 个、第 2 篇直接写第 2 个
- 多语种标题/场景/引导语 + 提示词（各语言提示词均含中文对应，如 `周末(weekend)`）
- **不设答题时限、不设字数下限**：被试按自己的节奏写，鼓励「写得越多越好」
- 实时字数统计（仅统计中文字符）
- 空作文不允许提交（提示「请先作答再继续」）；Ctrl+Enter 或按钮提交

### 6. 行为记录（FlexKeyLogger）
记录每种事件，附带相对 `stimulus_onset` 的毫秒时间戳：

| 事件类型 | 说明 | 场景 |
|----------|------|------|
| `stimulus_onset` | 刺激呈现（计时起点） | 所有题目 |
| `preview_option` | 首次预览选项 | 选择题 |
| `change_option` | 更改选项 | 选择题 |
| `select_option` | 确认选择 | 选择题 |
| `keydown` | 键盘按键 | 打字题 |
| `compositionstart/update/end` | IME 输入法事件 | 打字题 |
| `input` | 文本内容快照 | 打字题 |
| `click` | 鼠标点击位置 | 打字题 |
| `commit` | 打字确认提交 | 打字题 |
| `modification_marker` | 修改行为标记 | 所有题目 |

### 7. 修改行为检测（后处理）
提交前自动分析 actionLog，标记五种修改模式：
- **Type A**：同音选错（同一位置换字，时间差 < 5s）
- **Type B**：拼音拼错（IME 组合期间按退格键）
- **Type C**：反复换字（同位置 ≥ 3 种不同字符）
- **Type D**：整词重打（一次删除 ≥ 2 字符）
- **Type E**：光标跳跃修正（光标跳到之前位置）

### 8. 结束页
- 不展示分数（避免对被试产生反馈效应），只显示所选语言的答谢语
- 实验数据在最后一题提交时自动导出为 Excel（`exports/<邀请码>/`，未绑定账户的放 `exports/_unlinked/`）

### 9. 题间过渡
- 确认提交 → 显示逐字正误反馈（作文不显示对错）
- 点击「下一题」→ 直接进入下一题
- 未作答时点「下一题」无效；题目刚出现的 350ms 内忽略点击（防止连点误提交下一题）

### 10. 账户（邀请码登录）
- **入口顺序**：先选语言 → 下一屏直接输入邀请码 → 进入「我的账户」。所有提示都在被试刚选的语言里，不存在看不懂的中文入口
- **邀请码即账号**：3–16 位字母/数字，由研究者用 `tools/make_invite_codes.py` 生成后发放
  - 支持**按顺序批量生成**：默认 `S001`、`S002`…，再次运行会自动接着已有最大编号；可指定前缀与位数（如 `CHEN01`）
  - 支持**完全自定义**（如 `ZS01`），输入时自动大写并忽略空格/连字符
  - 账户页会显示被试自己的邀请码，方便核对
  - `--level / --role` 只是账户默认标记（练习起点用），**不影响**被试测试时自选 A/B 级，不需要两级分别发码
- **无密码、无注册**：被试只凭邀请码登录，登录态保持 90 天
- **我的账户页**：邀请码、昵称（先设置昵称才能开始测试）、已绑定测试列表（级别 / 完成题数 / 答对数 / 日期）、「开始测试」、练习（占位，即将开放）、返回首页、退出登录
- **绑定**：从账户「开始测试」进入的每场测试都用新 `session_id`，并自动绑定到当前账户（支持前测/后测）
- **导出按邀请码归类**：`exports/<邀请码>/session_*.xlsx`，未绑定账户的放 `exports/_unlinked/`；Excel 两张表都带 `invite_code` 列
- **安全**：Cookie 会话（HttpOnly + SameSite=Lax，HTTPS 下加 Secure），库里只存 token 的 sha256；同一 IP 连续失败 10 次锁 10 分钟
- 练习功能（按测试弱项定制）为下一阶段，见 `docs/account-practice-plan.md`

---

## 🔧 技术方法详解

### 后端（Python 纯标准库）

| 技术 | 用途 |
|------|------|
| `http.server.SimpleHTTPRequestHandler` | HTTP 服务器（GET/POST/OPTIONS） |
| `sqlite3` | 数据持久化，WAL 模式 |
| `json` | API 序列化 / 题目数据解析 |
| `uuid.uuid4()` | 生成会话 ID |
| `datetime.now(timezone.utc)` | UTC 时间戳 |
| `os.path` | 文件路径处理 |
| `urllib.parse.urlparse` | URL 路由解析 |

**API 接口：**
```
GET  /api/get_tasks         → { tasks: [...], total: N }
GET  /api/session/init      → { session_id: "uuid" }
POST /api/submit_trial      → { status: "ok" }
     Body: { session_id, question_id, user_language,
             participant_name, action_log, is_correct, duration_ms }

# 账户（邀请码）
POST /api/auth/code         → 邀请码登录 { code, session_id?, display_name? } → Set-Cookie
GET  /api/auth/me           → { user, tests }（未登录 401）
POST /api/auth/logout       → 清除会话 Cookie
POST /api/auth/link         → { session_id } 绑定一场测试（前测/后测）
POST /api/auth/profile      → { display_name } 修改昵称
```

**数据库表：**
- `questions`：id, question_type, target_word, stimulus_context, prompt_i18n (JSON), data_json (JSON), order_idx, level
- `experiment_data`：id, session_id, question_id, user_language, participant_name, action_log (JSON), is_correct, duration_ms, submitted_at
- `users`：id, code(邀请码), display_name, level, role, created_at, activated_at, last_login_at
- `user_test_links`：user_id, session_id, linked_at（账户 ↔ 正式测试，支持前测/后测）
- `auth_sessions`：token_hash, user_id, created_at, expires_at, user_agent

**题目同步逻辑：**
- 启动时从 `data/questions/<level>/<type>/questions.json` 读取全部题目
- 按 `(level, order_idx)` UPSERT 到数据库（题目 id 不变，旧实验数据引用不破）
- `init_db()` 使用 `CREATE TABLE IF NOT EXISTS`，每次启动都会补齐后加的表（账户三张表）

### 前端（原生 JS，零框架依赖）

| 文件 | 核心方法 | 功能 |
|------|----------|------|
| `utils.js` | `$(id)`, `show/hide/addClass/removeClass/toggleClass` | DOM 操作封装 |
| | `shuffle(arr)` | Fisher-Yates 洗牌算法 |
| | `apiGet(url)`, `apiPost(url, body)` | fetch API 封装 |
| | `extractChinese(s)`, `countChinese(s)` | 正则提取/统计中文字符 `[\u4e00-\u9fff]` |
| | `formatMs(ms)`, `formatPct(n, t)` | 毫秒 / 百分比格式化 |
| | `debounce(fn, ms)` | 防抖函数 |
| | `safeStringify(obj)`, `safeParse(str)` | 安全 JSON 序列化 |
| `i18n.js` | `t(key)` | 查字典翻译单个 key |
| | `get(obj)` | 多语种 JSON 取值（按当前语言回落） |
| | `apply()` | 遍历 `[data-i18n]` 元素批量替换文本 |
| | `setLang(code)` | 切换语言（更新 `document.documentElement.lang`） |
| `logger.js` | `start()` / `reset()` | 启动/重置日志（以 `performance.now()` 为时钟基准） |
| | `attachTyping(el)` | 对 textarea 绑定 keydown / composition / input / click 事件 |
| | `detach()` | 解绑所有事件 |
| | `recordPreview/Change/Select(idx)` | 选择题事件记录 |
| | `recordCommit(text, isCorrect, target)` | 打字提交记录 |
| | `detectModifications()` | 修改行为后处理分析 |
| | `getFinalLog()` | 获取完整日志（含 modification_marker） |
| `screen-manager.js` | `show(id)` | 切换可见屏幕（.active class 控制） |
| | `fixation(ms, callback, hintKey)` | 注视点遮罩层显示/隐藏 |
| | `fixationAsync(ms, hintKey)` | Promise 版本注视点 |
| `question-engine.js` | `render(q)` | 根据 `question_type` 分派渲染 |
| | `renderSelection(q)` | 渲染四选一选择题（A/B/C/D 固定标签、按钮绑定、Enter 确认） |
| | `renderPinyinInput(q)` | 渲染拼音打字题（拼音显示、打字区、汉字追踪器）；空输入不提交 |
| | `renderEssay(q)` | 作文选题阶段：多选 2 个话题 + 确定 |
| | `startEssayWriting(q, topic, ctx)` | 写作阶段：场景/提示词/字数统计（不限时） |
| | `submitEssay(q)` / `submitTypingAnswer(q)` | 提交当前打字/作文答案（空答案拦截） |
| | `showFeedbackSingle(...)` | 显示单题对错反馈面板 |
| | `updateCharTracker(value, target)` | 实时更新汉字正确/错误状态 |
| | `cleanup()` | 清理上一题的状态（事件绑定、DOM 状态） |
| `app.js` | `init()` | 应用初始化（初始化 session → 构建语言选择页 → 后台补交离线数据） |
| | `buildLangScreen()` | 构建语言选择页面 |
| | `loadTasksForLevel(level)` | 选级别后拉取对应题库 |
| | `startQuiz()` / `showCurrentQuestion()` | 开始/展示当前题目 |
| | `submitAndAdvance(q)` | 校验已作答 → 提交行为数据 → 推进到下一题；`duration_ms` 取作答事件时刻 |
| | `findAnswerEvent(log)` | 取 `select_option`/`commit` 作为作答时刻 |
| | `showReport()` | 显示答谢页（不展示分数） |

### CSS 设计

| 特性 | 实现 |
|------|------|
| **设计风格** | 中国风暖色调（宣纸底色 `#fdfaf3`、印章红 `#c43a31`、金色 `#b8860b`） |
| **中文字体** | 楷体优先：`KaiTi, STKaiti, Noto Serif SC` |
| **布局** | Flexbox 为主，最大宽度 680px 居中 |
| **响应式** | `@media (max-width: 500px)` 移动端适配 |
| **四屏切换** | `.screen { display: none }` + `.screen.active { display: block }` |
| **按钮动效** | `transform: translateY(-1px)` + `box-shadow` hover 效果 |
| **进度条** | 金色→红色渐变进度条（`transition: width 0.35s`） |
| **注视点遮罩** | 全屏固定层，`opacity` 淡入淡出 |
| **反馈面板** | 绿色 ✓ 正确 / 红色 ✗ 错误，逐行展示 |
| **汉字追踪器** | 方格展示每个字的输入状态（空/正确绿色/错误红色） |

---

## 🧪 测试

| 测试文件 | 内容 |
|----------|------|
| `tests/test_api.py` | 单元测试——直接导入 server.py 调用函数，验证：init_db、load_questions（各题型数量）、sync_questions_to_db、api_get_tasks、api_session_init、api_submit_trial（含重复提交幂等）、错误处理（缺字段、无效 action_log）、Excel 导出（不出现超长单元格） |
| `tests/test_backend.py` | 集成测试——启动 HTTP 服务器，通过 `urllib.request` 发起真实 HTTP 请求，验证：GET /api/get_tasks、GET /api/session/init、POST /api/submit_trial、静态文件服务、数据库完整性、错误方法返回 405、邀请码登录（Set-Cookie / 自动绑定 / 登出失效） |
| `tests/test_auth.py` | 邀请码账户测试——无效码、大小写/连字符规范化、登录下发 Cookie、`/api/auth/me`、绑定与自动绑定、幂等、改昵称、登出、登录限流（429）、删除账户 |
| `tests/test_migration.py` | 旧库迁移 + 题库同步验证 |
| `tests/test_frontend_flow.js` | 前端流程冒烟测试（零依赖 Node）——用最小 DOM 桩跑完 17 题，验证：未作答不能推进、空输入不能提交、连点不误提交、`duration_ms` 等于作答时刻、作文两篇选题逻辑、答谢页开通账户 → 账户页 → 登出 |

> 所有测试脚本都使用独立的临时 `DATA_DIR`，**不会**改动项目根目录的 `data.db` 与 `exports/`，并在结束时清理临时目录。

运行方式：
```bash
cd ThesisProject
python tests/test_api.py         # 单元测试（无需启动服务器）
python tests/test_backend.py     # 集成测试（自动启动/停止服务器，端口 5055）
python tests/test_auth.py        # 邀请码账户测试
python tests/test_migration.py   # 迁移验证
python tools/verify_upsert.py    # UPSERT 回归验证
node tests/test_frontend_flow.js # 前端流程冒烟测试
```

---

## 🚀 启动方式

```bash
cd /home/suyuwenwenwen/chll-test
python server.py
```

访问 `http://localhost:5000`

服务启动时自动：
1. 如 `data.db` 不存在则执行 `schema.sql` 建表
2. 从 `data/questions/*/questions.json` 读取并同步题目到数据库
3. 开始监听 HTTP 请求

---

## 📊 总题量统计

| 题型 | 数量 |
|------|------|
| T1 形旁辨析 | 3 |
| T2 拼音输入 | 3 |
| T3 模糊音判断 | 3 |
| T4 语境选词 | 3 |
| T5 形近字辨识 | 3 |
| T6 小作文（5 选 2 选题池） | 2 |
| **合计** | **17 题** |

---

## 🔑 核心技术栈总结

- **后端**：Python 3（仅标准库：`http.server` + `sqlite3` + `json` + `uuid`）
- **前端**：原生 JavaScript（零 npm 依赖、零框架）、HTML5、CSS3
- **数据库**：SQLite（WAL 模式）
- **国际化**：前端 JS 字典 + `[data-i18n]` 属性驱动
- **计时**：`performance.now()` 毫秒级高精度计时
- **行为记录**：完整 IME 事件链路（compositionstart → compositionupdate → compositionend → input）+ 修改模式检测
- **测试**：Python `unittest` 风格 + `importlib` 模块导入 + subprocess 集成测试

---

## 📝 变更日志（按时间顺序）

### 2026-06-26 — Excel 导出与会话级数据打包
- 新增会话级 Excel 导出接口：`POST /api/export_session`
- 导出工作簿包含两张表：`session_summary` 与 `action_log_detail`
- `session_summary` 汇总每道题的题目信息、正确性、时长、修改行为计数和分析摘要
- `action_log_detail` 保留每条行为事件的完整 JSON 记录，便于后续深度分析
- 报告页新增“导出 Excel”按钮，点击后下载包含本次会话全部行为轨迹的 `.xlsx` 文件
- 回归测试已覆盖导出接口，确保生成的 Excel 文件具有有效的 Office Open XML 头

### 2026-06-26 — 行为日志与报告增强
- 扩展了 `logger.js` 的事件采集范围，覆盖更多输入与修改行为线索
- 报告页新增逐题修改摘要与错误类型分布展示
- 每次提交的 trial 数据会同步携带分析摘要，便于后续统计与导出

### 2026-06-26 — 静态资源与首屏渲染修复
- 修复了 Windows 环境下静态资源路径处理导致的 CSS/JS 404 问题
- 补齐了报告页所需 DOM 节点，避免初始化时报错

### 2026-07-19 — 固定顺序出题与预处理选项顺序
- 取消了按题型内随机打乱的抽题逻辑，改为所有题目按固定顺序依次出题，便于标准化能力测试
- 选择题选项改为在题目加载阶段进行一次预处理打乱，避免前端渲染时再做随机化，逻辑更清晰且结果更稳定
- 题目顺序与选项顺序现在都由服务端统一生成，确保不同被试看到的题目顺序一致

### 2026-07-19 — 修复题目跳过问题并简化结果页
- 修复了前端翻页时重复触发提交/推进导致的“只显示奇数题”的问题，确保每道题都会正常推进到下一题
- 移除了题间注视点遮罩的流程，当前测试中不再显示注视点界面
- 将测试结果页精简为仅展示答对题目数量（如 10/15），并加入了多语种感谢语，便于被试结束后获得更直接的反馈
- 后端实验数据导出逻辑保持不变，仍保留会话级 Excel 导出与原有行为日志结构

### 2026-08-02 — 修复"下一题"双处理器跳题 bug（恢复完整的 FlexKeyLogger 数据导出）
**问题定位**：`btn-next` 同时挂着两个点击处理器：
1. `attachGlobalHandlers` 中的 `addEventListener('click', () => advanceQuestion())`——直接推进、**跳过当前题提交**
2. `showCurrentQuestion` 中的 `onclick = () => submitAndAdvance(q)`——提交后推进

两个处理器每次点击都同时触发，导致：奇数题从未提交、偶数题以空日志（duration≈0ms）提交、作文题永远不被正确提交（其日志被记到上一题的 question_id 下）。最终自动导出的 Excel 只含约半数题目、且无作文数据，表现为"导出不可用/不完整"。

**修复内容**：
- `app.js`：删除 `btn-next` 上冗余的 `addEventListener('click', advanceQuestion)`（根因）；`showCurrentQuestion` 对所有题型（含作文）统一重新绑定 `btn-next.onclick`，消除上一题残留处理器；`advanceQuestion` 在渲染下一题前复位 `isAdvancing`
- `question-engine.js`：移除废弃的 `onComplete` 回调机制（作文改由"下一题"按钮正常提交）；修复输入事件监听器随题目累积的泄漏（字符追踪器/字数统计）
- `server.py`：修复 `serve_static` 在 Windows 下 `static/` 前缀剥离失败（正斜杠 vs 反斜杠）导致的 `/static/...` 404，并增加路径穿越防护；精简导出工作簿中题型×修改指标区分逻辑
- `tests/`：修复 `test_backend.py` 硬编码 Linux 路径、`select.select` 不支持 Windows 管道、子进程输出缓冲、服务器未就绪竞态、GBK 无法输出 emoji 等问题；`test_api.py` 增加 UTF-8 输出配置
- **验证**：浏览器端到端跑完整 15 题（含作文），确认 15 题全部提交、作文携带 `is_last_trial=true`、报告正确计分（14/14）、自动导出 `session_summary`（15 行）+ `action_log_detail`（73 行）数据完整

### 2026-08-04 — 前端交互优化 + 移除作文题 + 部署就绪
**交互与界面**
- 语言页：选中语言后下方显示「选择 {nativeName} 进行测试」反馈句（nativeName 用该语言母语表达，反馈句按所选语言本地化）；底部按钮改为圆形 ✅ 图标
- 欢迎页：新增三段多语种提示（感谢语 / 测试简介"这是一个关于拼音输入时汉字辨认效率的小测试" / 约 5 分钟专注提醒）；姓名标签改为"真实姓名或昵称/代号"（en nickname / vi biệt danh / ja ニックネーム / ko 닉네임）
- 移除作文题：`QUESTION_TYPES` 删除 essay（题量 15→14），渲染代码与题目数据保留可逆；报告自动以 14 题为分母
- 报告页：只显示所选语言的答谢语（"非常感谢您抽出宝贵时间参加这个测试！😊"）+ 🎉 图标；移除分数展示与"重新开始"按钮（不给被试反馈效应，对实验更规范）
- 丝滑 + 无滚动：`html/body overflow:hidden` 锁定视口、`.app-shell` 100dvh flex 布局、屏幕切换淡入动画、反馈面板/语言反馈句淡入、极端小屏仅卡片内部滚动；`init()` 期间显示加载动画（海外网络慢时体验更友好）

**部署就绪**
- `PORT` / `DATA_DIR` 支持环境变量（云端挂载持久磁盘时防重启丢数据）
- 新增 `requirements.txt`（openpyxl）
- 新增管理员下载接口 `GET /api/admin/sessions?token=xxx`：把所有会话 Excel 打包 zip 下载（口令从 `ADMIN_TOKEN` 环境变量读取）
- 新增邮件推送：每场测试完成自动把该会话 xlsx 以附件发送到研究者邮箱（`SMTP_*` / `MAIL_TO` 环境变量，未配置或发送失败仅记日志）
- 前端提交容错：提交失败自动重试 3 次，仍失败则暂存到 localStorage，下次打开页面自动补交
- **验证**：单元/集成测试全绿（14 题）；浏览器端到端 14 题全流程通过（越南语界面、报告只显示越南语答谢语、无滚动条）；管理员接口 403/200 鉴权正确；自动导出正常

### 2026-08-05 — HSK 双级别题库重构 + 全题多语言翻译 + 双作文 + 部署配置隔离
**A. HSK 双级别题库重构（按认读字表/词汇表分级，提交 f2455ee）**
- 新增两套独立题库 `data/questions/hsk12`（HSK1-2，学约 6 个月~1 年）与 `hsk34`（HSK3-4，学约 1.5~2 年），每套 15 道非作文题（5 题型 × 3，目标字/干扰项按 HSK 认读字表严格分级）
- 新增级别选择屏（A/B 两张卡片，5 语言文案）；`questions` 表加 `level` 列、`experiment_data` 加 `test_level` 列，旧题库保留为 `legacy` 不清除
- 题目引导语（如"请选择正确的字填空："）改为高亮胶囊样式，一眼可见
- 恢复作文题：看图写话（3 张顺序图片：进店→点菜→享用，`static/img/essay/`，压缩到 ~60KB），"写得越多越好"引导，计时 600s 兜底自动交卷
- 新增题库生成器 `tools/build_question_banks.py`，JSON 文件驱动，可整体重构后重跑

**B. 全题多语言翻译 + 新增故乡文字作文（提交 a87ff79）**
- 所有题目（含作文）中文题干下方新增所选语言翻译（`stimulus_i18n`，en/vi/ja/ko），与题干同等形式、平实显示不强调；作文改为中文场景在上、翻译在下，提示词仍本地化
- 新增第二道文字作文"如果有朋友来到你的故乡…"（旅游景点/特色美食/新奇文化），两级别共用 → 每套均为两道作文（看图写话 + 故乡作文），每级共 **17 题**

**C. 部署配置隔离（提交 a87ff79）**
- `wsgi.py` 改为从 gitignored 的 `local_config.py` 读取配置（`try import → 环境变量兜底`），新增 `local_config.example.py` 模板；以后 `git pull` 永不覆盖服务器上的真实配置

**验证**
- 三套测试全绿：`test_migration`（legacy 14 + hsk12 17 + hsk34 17）、`test_api`（每级 17、2 作文、`stimulus_i18n` 断言）、`test_backend`（17/17、DB 34 题）
- 浏览器端到端通过（英文界面：选择题/拼音题/作文题翻译行正确显示，16 看图写话 + 17 故乡作文在末尾）

### 2026-08-06 — 移动端 IME 日志平台差异分析与字段增强
**背景**：手机端测试发现 iOS 能记录拼音→汉字轨迹（`pengy→朋友`），安卓（小米/三星）只能记录汉字。

**根因（已用真实导出数据证实，平台硬限制，非代码 bug）**
- iOS Safari/WebKit：IME 组合拼音直接写入 `textarea.value`，`keydown.key` 为真实字母（`x`/`i`/`e`），`compositionupdate.data`/`beforeinput.data` 均为拼音（`xie`）
- Android Chrome：拼音只在系统候选栏，**不写入 DOM**——`keydown.key`=`Unidentified`、`compositionupdate.data` 为空、`beforeinput.inputType`=`insertText` 且 `data` 直接是**汉字片段**（"好吃"、"，"）
- 结论：网页无法读取安卓系统输入法的拼音（无公开 API），无法通过前端代码在安卓上还原拼音轨迹

**字段增强（logger.js）**
- `stimulus_onset` 新增 `platform`（ios/android/windows/mac/unknown），每份数据自带设备标识，便于按平台分组分析
- `keydown` 新增 `code`（iOS 给出 `KeyX` 等物理键码；安卓触摸键盘为 `Unidentified`，用于佐证平台差异）
- `beforeinput` 新增 `composing`（`e.isComposing`，区分组合期/提交期）

**安卓数据的替代价值**：安卓 `beforeinput.data` 为**逐词汉字输入序列**（"好吃"→"，"→"我们"…），粒度比 iOS 的 value 快照更细，可重建"打了哪些词、每词几字"的打字过程；论文/分析中应注明 iOS 含完整拼音轨迹、安卓仅含汉字提交结果。

### 2026-08-06 — 摒弃邮件推送与管理下载接口（移入废弃文件夹）
- 确认不再使用邮件推送（`send_session_email`）与管理员下载接口（`api_admin_sessions`），数据直接从服务器 `exports/` 目录获取
- 相关代码从 `server.py` 移入 `deprecated/mail_and_admin.py`（含恢复说明），`server.py` 相应移除 `smtplib`/`email.*`/`zipfile` imports、SMTP/ADMIN_TOKEN 常量、调用点与路由
- `wsgi.py` 不再设置占位配置；`local_config.py` 简化为"无需配置"（注释保留将来启用方法）
- 验证：API 测试全绿（34 题、17/级、导出正常，不再有邮件日志）

### 2026-08-06 — 题库同步改 UPSERT + 线上部署问题定位
- **问题**：线上 Reload 后仍是旧版（16 题、无翻译题干）。定位两处根因：
  1. PythonAnywhere 的 WSGI 入口是 `/var/www/suyuwenwenwen_pythonanywhere_com_wsgi.py`（默认文件），其内容为引导代码（`from wsgi import application`）指向项目——该引导一直正确；
  2. 真正根因是数据库旧题库：`sync_questions_to_db` 只在"级别缺失"时插入，服务器库已有旧 16 题 → 新代码跳过更新
- **修复**：`sync_questions_to_db` 改为 **UPSERT**（按 `(level, order_idx)` 更新或插入，题目 id 不变 → 实验数据引用完好）。改题库后 pull + Reload 自动生效。新增 `tools/verify_upsert.py` 回归验证（模拟旧 16 题库 → 更新为 17 题/级、essay=2、含 `stimulus_i18n`、旧 id 保留）
- 验证：三套测试全绿 + UPSERT 场景验证通过

### 2026-08-06 — 作文提交提示按是否最后一题区分
- **问题**：`submitEssay` 无条件显示"感谢您的参与，所有数据已保存"，但每套现在有两道作文（第 16 看图写话 + 第 17 故乡），第一道提交后不应显示致谢
- **修复**：`app.js` 渲染每题时在 `quiz-card` 标记 `isLast`（`currentIdx+1 >= tasks.length`，与后端 `is_last_trial` 一致）；`question-engine.js` 按 `isLast` 显示——非末题显示「已提交，请继续下一题」，末题才显示致谢；`i18n.js` 新增 `essay_submitted` 5 语言文案
- 验证：浏览器实测第 16 题提交显示"已提交，请继续下一题"、第 17 题显示致谢、全流程到完成页正常

### 2026-08-06 — 安卓/iOS 输入差异：三种解决方案（**待商议，未实施**）
**背景**：iOS 可记录拼音→汉字轨迹（`pengy→朋友`），安卓只能记录汉字（拼音在系统候选栏，网页无法读取，平台硬限制，已用真实数据证实：`keydown.key=Unidentified`、`compositionupdate.data` 空、`beforeinput.data` 为汉字）。

- **方案 A（推荐）— 数据分析补偿**：利用安卓已有的逐词汉字序列（`beforeinput.data`）+ 事件时间戳，在导出 Excel 时生成"打字过程摘要"（打了哪些词、每词几字、每词输入耗时、修改行为），使安卓数据可分析打字过程（词级粒度），iOS 保留拼音级粒度，论文注明差异即可
- **方案 B（最省事）— 分平台分析**：iOS 做拼音→汉字映射分析，安卓做"逐词输入 + 修改行为"分析，不动代码，仅论文方法部分说明平台差异
- **方案 C（不推荐）— 网页内嵌拼音键盘**：网页自渲染键盘以 100% 记录按键与拼音，但改变实验生态（被试不再用系统输入法），与研究主题冲突，不可取

**建议**：A + B 组合；待与用户进一步商议后实施。

### 2026-08-16 — 作文改为选题池（被试自选 2 个话题来写）
- **废弃**：原两篇固定作文（看图写话 + 故乡文字作文）及其 3 张作文图片（移入 `deprecated/essay-images/`）
- **选题池**：5 个开放话题（🌤️我的周末 / 🍜我最喜欢的食物 / 👨‍👩‍👧我的家人 / 🐶如果我能养一只宠物 / ✈️我最想去的地方），每个含 emoji、5 语言标题/题干/引导语、提示词（**各语言提示词均含中文对应**，如 `周末(weekend)`），方便学习者知道写什么
- **交互**：每级 2 道作文共用选题池；被试进入作文题先选 1 个话题再写作；第二篇作文选题时**自动排除已选话题**（不重复）
- **实现**：`renderEssay` 拆为"选题阶段 + 写作阶段"；`app.js` 用 `state.essayChosenTopics` 跨题记录 + `quiz-card.dataset.chosen`（在 render 前设置）；`logger.js` 新增 `essay_topic_selected` 事件（导出可分析被试选了哪些话题）；`server.py` `data_keys` 加 `"topics"`；`build_question_banks.py` 重写作文部分；`test_api.py` 断言改为 topics 结构、`test_backend.py` 静态文件列表更新
- **验证**：三套测试全绿；浏览器端到端（第 16 题 5 话题选题→写作→"已提交，请继续下一题"；第 17 题剩 4 话题排除已选→写作→致谢→完成页）；导出含 2 条 `essay_topic_selected` 事件

### 2026-08-16 — 作文一次选 2 个话题 + 答题分区提示
- **交互升级**：作文改为**一次性选满 2 个话题**再确定——选题界面突出"两个"（标题/计数 `Selected X / 2`/“请选满 2 个”提示），确定按钮选满 2 个才可用；确定后统一记录 2 条 `essay_topic_selected`（带 `order: 1/2`），第 1 篇写第 1 个话题，第 2 篇**直接写第 2 个**（不再显示选题界面）
- **前导语润色**：进入作文题显示“接下来是作文题：请选择两个你感兴趣的话题，用中文进行简单的表达。写得越多越好…”（5 语言）
- **答题分区提示**：进度条上方新增分区标签——客观题显示“一、客观题 / Part 1 · Objective Questions”，作文题显示“二、作文题 / Part 2 · Essay Writing”（5 语言）
- **实现**：`renderEssay` 多选+确定逻辑（`chosen.length===2` 时第二篇直接写第 2 个）；`app.js` 从 action_log 提取 2 条选题（按 order 排序）存 `state.essayChosenTopics`；`logger.recordEssayTopic` 加 `order`；`index.html` 加 `#quiz-section` 分区标签；CSS 加前导语/计数/选中态/确定按钮/分区标签样式
- **验证**：英文界面端到端通过（Part 1 客观题→Part 2 作文题→选 Food+Travel→写第 1 篇"Submitted. Continue"→第 2 篇直接写 Travel→致谢→完成页）；导出含 2 条带 `order` 的 `essay_topic_selected`

### 2026-08-16 — 清理废弃文件与死代码
- **删除文件**：`seed_data.py`（旧版种子数据，`pinyin_to_char` 题型早已废弃）、`static/i18n.json`（未被任何页面引用，文案已全部迁入 `i18n.js`）、`fly.toml`/`Dockerfile`/`.dockerignore`（Render/Fly 弃用残留，未跟踪）、空目录 `static/img/essay/`
- **清理死代码**：`style.css` 删除看图写话的 `.essay-images/.essay-figure/.essay-img/.essay-step` 样式；`i18n.js` 删除 `essay_step_prefix/essay_step_suffix`（5 语言，作文已改为选题池，不再使用）
- **更新文档**：`PROJECT_OVERVIEW.md` 文件结构图更新为当前实际结构（hsk12/hsk34 题库、tools/、deprecated/、三套测试）

### 2026-08-16 — 部署指南置顶
- 在 `PROJECT_OVERVIEW.md` 最顶部新增「🚀 部署指南（置顶）」区块：`git pull` → Web 页 Reload，含无需配置说明、UPSERT 自动同步说明、验证步骤与常规流程

### 2026-11-30 — 数据有效性修复 + 取消作文时限 + 测试隔离
**A. 反应时口径修正（P0）**
- `duration_ms` 原先取「刺激呈现 → 点下一题」，把看对错反馈的时间也算进去（真实手机数据中位数偏大 211ms、最大 17s）
- 改为取**作答事件时刻**：选择题 `select_option`、打字/作文 `commit`（`app.js` `findAnswerEvent`）

**B. 零内容试次（P0）**
- 历史导出中 215 条试次有 55 条没有任何作答事件；2026-08-16 的 4 场真实走查每场 3 条，且 3 道拼音题全被空提交记为答错
- 新增三重守卫：① 没有作答事件时点「下一题」不推进；② 拼音/作文空输入不提交并提示「请先作答再继续」；③ 题目渲染后 350ms 内忽略「下一题」点击（防连点误提交下一题）

**C. 作文取消时限（按导师/用户意见）**
- 删除倒计时器、`time_limit_seconds` 自动交卷逻辑与相关样式；作文只显示字数，不限时、无字数下限
- 欢迎页删除「约 8 分钟」等时间提示（5 语言），改为「请按自己的节奏作答，不用着急」
- 保留「写得越多越好」引导（指导老师建议）
- 欢迎页文案同步为「选择题 + 拼音输入 + 从话题中选两个写一写」，不再提看图写话

**D. 导出与后端健壮性**
- `session_summary` 不再写整段 `action_log_json`：Excel 单元格上限 32767 字符，长作文日志会被 openpyxl 静默截断成非法 JSON；完整事件仍在 `action_log_detail` 表
- `api_submit_trial` 按 `(session_id, question_id)` 幂等去重：网络重试/本地补交不再产生重复试次
- 路径存在但方法不对返回 405（原先落到静态文件 404）；`wsgi.py` 状态行改为 `code + 正确 reason`
- `data_keys` 精简：移除 `min_chars/max_chars/time_limit_seconds/chat_style/scenario_i18n/hints_i18n`

**E. 测试隔离与新增测试（P1）**
- `tests/test_api.py`、`test_backend.py`、`test_migration.py`、`tools/verify_upsert.py` 统一改用临时 `DATA_DIR`，**不再删除项目根目录的 `data.db`**
- 新增 `tests/test_frontend_flow.js`：零依赖 Node + 最小 DOM 桩跑完 17 题，回归以上守卫、`duration_ms` 口径、作文两篇选题逻辑
- 新增断言：重复提交幂等、导出无超长单元格、错误方法 405

**F. 死代码清理**
- i18n 删除 23 个不再使用的键（诊断报告、看图写话、计时、旧提示语等）并新增 `need_answer`
- `utils.js` 删除 11 个无调用函数；CSS 删除注视点、报告详情、错因柱状图、`.essay-timer` 等样式；移除注视点遮罩 DOM 与 `ScreenManager.fixation*`
- `build_question_banks.py` 的作文定义与 docstring 同步（不再生成时限/字数/图片字段）

**G. 说明（数据安全）**
- 本次修复过程中，因旧版 `tests/test_api.py` 会 `os.remove(data.db)`，本地 `data.db` 被重置过一次；线上 PythonAnywhere 库未受影响，本地历史 QA 数据在 `exports/` 中均有完整会话导出。现已通过临时 `DATA_DIR` 从根上消除该风险

### 2026-11-30 — 账户系统（邀请码登录 + 绑定正式测试）
**A. 登录方式：邀请码即账号**
- 新增 `users` 表：8 位邀请码（字符集去掉 I/O/0/1）、昵称、级别、角色；**无密码、无注册**
- 新增 `tools/make_invite_codes.py`：研究者批量发码 / 查看使用状态 / 删除账户
- 输入规范化：自动大写并忽略空格与连字符（`abcd-2345` = `ABCD2345`）
- 登录限流：同一 IP 连续失败 10 次锁定 10 分钟（`429`）

**B. 会话与安全**
- 新增 `auth_sessions` 表：Cookie 放随机 token，库里只存其 sha256；HttpOnly + SameSite=Lax，HTTPS 下加 Secure，有效期 90 天
- `wsgi.py` / `server.py` 支持透传 `Set-Cookie`（`route()` 现在可返回 `(status, payload, headers)`）
- 路由新增 `/api/auth/code|me|logout|link|profile`

**C. 绑定正式测试**
- 新增 `user_test_links` 表（多对多，支持前测/后测）与 `experiment_data` **无任何改动**
- 三种入口：语言页「已有邀请码？进入练习」、欢迎页姓名下方「邀请码（选填）」、答谢页「用邀请码开通」
- 已登录状态下提交试次会自动把该 `session_id` 绑定到账户
- 删除账户时清理会话与绑定，但**保留正式测试数据**（论文数据不受影响）

**D. 前端**
- 新增 `static/js/auth.js`、`scr-login`（输入邀请码）、`scr-account`（昵称可改、测试记录列表、退出登录）
- 答谢页新增「用邀请码开通」区块，开通成功后可直接进入账户页
- i18n 新增 27 个键 × 5 语言（登录/账户/开通）

**E. 验证**
- `tests/test_auth.py` 11 项全绿（含限流、幂等、登出失效、删除账户）
- `tests/test_backend.py` 新增 HTTP 级验证（Set-Cookie、自动绑定、登出 401）
- `tests/test_frontend_flow.js` 扩展：答谢页开通 → 账户页 → 登出
- 旧库迁移验证：`init_db()` 改为每次启动都执行（全部 `CREATE TABLE IF NOT EXISTS`），旧库自动补齐三张账户表，已有题目与实验数据不变

### 2026-11-30 — 账户导航改版：先选语言 → 输邀请码 → 账户为家
- **问题**：原先邀请码入口藏在语言页底部的小字链接里，被试（尤其非中文母语者）不知道要点它；且语言页默认中文，提示对海外被试不可读
- **新流程**：语言选择 → ✅ → **邀请码页（已是被试选中的语言）** → 我的账户 →「开始测试」→ 测试说明 → 级别 → 17 题 → 答谢页 →「回到我的账户」
- 去掉语言页链接、欢迎页的姓名与邀请码输入框、答谢页的开通框；姓名统一取账户昵称，未设昵称时账户页提示设置并暂时禁用「开始测试」
- 每场测试都重新申请 `session_id`（此前复用会导致第二场被服务端幂等去重挡住）
- i18n 相应增删：新增 `account_start_test / account_practice / account_practice_soon / account_setup_hint / report_back_account`，删除 `lang_practice_link / welcome_label / name_placeholder / welcome_code_* / report_activate_*`

### 2026-12-02 — 邀请码自定义与顺序化 + 导出按邀请码分文件夹
- **邀请码规则**：从固定 8 位改为 **3–16 位字母/数字**，可自定义；登录时仍自动大写、忽略空格与连字符
- **发码工具**：`tools/make_invite_codes.py` 支持
  - `--count N` 默认顺序生成 `S001、S002…`；再次运行会**接着该前缀已有的最大编号**继续，不会重号
  - `--prefix CHEN --width 2` → `CHEN01…`；`--code ZS01` 可完全自定义（可重复传多个）
  - 自定义码会先校验原始输入：中文、标点等会被明确拒绝，不再静默吞掉；`--list` 可查看激活状态与绑定测试数
- **账户页**：显示被试自己的邀请码（5 语言文案），方便与研究者核对
- **导出归类**：每场测试按绑定账户写入 `exports/<邀请码>/session_<id>_<时间>.xlsx`；未绑定账户的写入 `exports/_unlinked/`
- **Excel 列**：`session_summary` 与 `action_log_detail` 都新增 `invite_code` 列，合并多份数据时可直接按码分组
- **验证**：`test_api.py` 新增「导出进入邀请码目录」「invite_code 列正确」断言；`test_auth.py` 新增 `S001` 短码登录；前端流程测试断言账户页展示邀请码；发码工具实测顺序续号、自定义、非法输入拒绝
