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
-- essay:                { "scenario_i18n":{},"prompt_i18n":{},"hints_i18n":{},"min_chars":30,"max_chars":200,"time_limit_seconds":480,"chat_style":true,
--                        "images":["img/essay/xxx.jpg",...] (可选看图写话图片，相对 static/ 根路径) }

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
    duration_ms       INTEGER DEFAULT 0,       -- stimulus_onset → 最后事件 (ms)
    submitted_at      TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (question_id) REFERENCES questions(id)
);

-- action_log 事件类型：
--   { "event":"stimulus_onset", "ts":0, "stimulus":"..." }
--   { "event":"keydown", "key":"a", "composing":false, "ts":450, "caretPos":0 }
--   { "event":"compositionstart", "ts":500, "caretPos":0 }
--   { "event":"compositionupdate", "data":"qi", "ts":620 }
--   { "event":"compositionend", "data":"请", "ts":1350, "caretPos":0 }
--   { "event":"input", "value":"请", "ts":1360 }
--   { "event":"click", "ts":2000, "caretPos":1 }

-- 选择题事件（selection 题型）：
--   { "event":"preview_option", "idx":0, "ts":1200 }
--   { "event":"change_option", "from":0, "to":2, "ts":2500 }
--   { "event":"select_option", "idx":2, "is_correct":true, "ts":3400 }

-- 修改行为后处理标记（提交前在 action_log 末尾追加）：
--   { "event":"modification_marker", "type":"TypeA", "char_idx":0, "from":"事","to":"是" }
--   Types: TypeA(同音选错) TypeB(拼音拼错) TypeC(反复换字) TypeD(整词重打) TypeE(光标跳跃)

CREATE INDEX IF NOT EXISTS idx_experiment_session ON experiment_data(session_id);
CREATE INDEX IF NOT EXISTS idx_experiment_question ON experiment_data(question_id);
CREATE INDEX IF NOT EXISTS idx_experiment_submitted ON experiment_data(submitted_at);
