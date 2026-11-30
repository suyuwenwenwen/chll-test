-- ============================================================
-- 汉字电写能力诊断系统 — 数据库 Schema v2
-- Chinese Character E-Writing Diagnostic System
-- ============================================================

-- ── Questions ─────────────────────────────────────────────
-- 每道题的核心数据。题型用 question_type 区分，
-- 各题型特有字段存入 data_json（JSON blob）。

CREATE TABLE IF NOT EXISTS questions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    question_type     TEXT NOT NULL,          -- 题型标识
    target_word       TEXT NOT NULL DEFAULT '', -- 正确答案（essay 为空）
    stimulus_context  TEXT NOT NULL DEFAULT '', -- 题干文本（拼音/语境句/问题描述）
    prompt_i18n       TEXT NOT NULL DEFAULT '{}', -- JSON: 引导语 i18n (zh/en/vi/ja/ko)
    data_json         TEXT NOT NULL DEFAULT '{}', -- JSON: 题型特有数据
    order_idx         INTEGER DEFAULT 0,       -- 题型内排序
    level             TEXT NOT NULL DEFAULT 'legacy' -- 题库级别: hsk12 / hsk34 / legacy(旧题库保留)
);

-- question_type 枚举：
--   selection_radical    T1 形旁辨析
--   pinyin_input         T2 拼音输入
--   selection_phonetic   T3 模糊音判断
--   selection_context    T4 语境选词
--   selection_graphic    T5 形近字辨识
--   essay                T6 小作文

-- data_json 结构（按题型）：
-- selection_radical:    { "options": [{ "char","label","is_target","distractor_type" },...] }
-- pinyin_input:         { "show_pinyin": bool, "stimulus_pinyin": "", "phonetic_trap": {...} }
-- selection_phonetic:   { "options": [{ "char","label","is_target","distractor_type" },...] }
-- selection_context:    { "options": [{ "char","label","is_target","distractor_type" },...] }
-- selection_graphic:    { "options": [{ "char","label","is_target","distractor_type" },...] }
-- essay:                { "topics":[{ "id","emoji","title_i18n","scenario_i18n","prompt_i18n","hints_i18n" },...],
--                        "images":[] }（作文不设时限/字数上限，被试自选 2 个话题）

-- ── Experiment Data ──────────────────────────────────────
-- 每次答题完成后提交一条记录。action_log 为完整行为序列 JSON。

CREATE TABLE IF NOT EXISTS experiment_data (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id        TEXT NOT NULL,
    question_id       INTEGER NOT NULL,
    user_language     TEXT NOT NULL DEFAULT 'zh',
    participant_name  TEXT NOT NULL DEFAULT '',
    test_level        TEXT NOT NULL DEFAULT '', -- 被试选择的级别: hsk12 / hsk34
    action_log        TEXT NOT NULL,           -- JSON: 完整击键/选择行为序列
    is_correct        INTEGER DEFAULT 0,       -- 1=正确 0=错误 (essay 为 -1)
    duration_ms       INTEGER DEFAULT 0,       -- 反应时：stimulus_onset → 作答事件(select_option/commit) (ms)
    submitted_at      TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (question_id) REFERENCES questions(id)
);

-- 同一会话的同一道题只应有一条记录（服务端按 (session_id, question_id) 幂等去重）。

-- action_log 事件类型：
--   { "event":"stimulus_onset", "ts":0, "stimulus":"...", "platform":"ios|android|windows|mac|unknown" }
--   { "event":"keydown", "key":"a", "code":"KeyA", "composing":false, "caretPos":0, "ts":450 }
--   { "event":"beforeinput", "inputType":"insertCompositionText", "data":"xie", "composing":true, "value":"", "ts":500 }
--   { "event":"compositionstart", "caretPos":0, "ts":500 }
--   { "event":"compositionupdate", "data":"qi", "ts":620 }
--   { "event":"compositionend", "data":"请", "caretPos":0, "ts":1350 }
--   { "event":"input", "value":"请", "caretPos":1, "ts":1360 }
--   { "event":"selectionchange", "caretPos":1, "ts":1400 }
--   { "event":"click", "caretPos":1, "ts":2000 }
--   { "event":"commit", "text":"请", "is_correct":true, "target_word":"请", "ts":3100 }

-- 选择题事件（selection 题型）：
--   { "event":"preview_option", "idx":0, "char":"请", "ts":1200 }
--   { "event":"change_option", "from":0, "to":2, "fromChar":"请", "toChar":"情", "ts":2500 }
--   { "event":"select_option", "idx":2, "is_correct":true, "char":"情", "ts":3400 }

-- 作文选题事件（essay 题型，选满 2 个话题时一次记录两条，order 1/2）：
--   { "event":"essay_topic_selected", "topic_id":"weekend", "topic_title":"我的周末", "order":1, "ts":1800 }

-- 修改行为后处理标记（提交前由 detectModifications() 追加）：
--   { "event":"modification_marker", "type":"TypeA", "caretPos":0, "from":"事","to":"是", "ts":..." }
--   Types: TypeA(同音选错) TypeB(拼音拼错) TypeC(反复换字) TypeD(整词重打) TypeE(光标跳跃)
--   { "event":"analysis_summary", "counts":{...}, "markers":[...], "selection_changes":N }

CREATE INDEX IF NOT EXISTS idx_experiment_session ON experiment_data(session_id);
CREATE INDEX IF NOT EXISTS idx_experiment_question ON experiment_data(question_id);
CREATE INDEX IF NOT EXISTS idx_experiment_submitted ON experiment_data(submitted_at);

-- ── Accounts（邀请码即账号；无密码、无注册） ──────────────
-- 邀请码由研究者在命令行生成（tools/make_invite_codes.py）后发给被试。
-- 被试只输入邀请码即可登录；登录态用 Cookie 会话维持。

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    code          TEXT NOT NULL UNIQUE,            -- 8 位邀请码（同时是登录凭证）
    display_name  TEXT NOT NULL DEFAULT '',        -- 昵称/代号（不收集真实姓名）
    level         TEXT NOT NULL DEFAULT 'hsk12',   -- 练习起点级别
    role          TEXT NOT NULL DEFAULT 'learner', -- learner / researcher
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    activated_at  TEXT,                            -- 首次登录时间
    last_login_at TEXT
);

-- 账户 ↔ 正式测试会话（多对多：支持前测/后测）
CREATE TABLE IF NOT EXISTS user_test_links (
    user_id    INTEGER NOT NULL,
    session_id TEXT NOT NULL,
    linked_at  TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, session_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 登录会话：Cookie 里放随机 token，库里只存 token 的 sha256
CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL,
    user_agent TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_user_test_links_session ON user_test_links(session_id);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_user ON auth_sessions(user_id);
