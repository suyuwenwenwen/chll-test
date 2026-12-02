#!/usr/bin/env node
/**
 * 前端流程冒烟测试（零依赖：node tests/test_frontend_flow.js）
 *
 * 用最小 DOM 桩加载 static/js/*.js，模拟一名被试完成 17 题（15 客观 + 2 作文），
 * 覆盖本次修复的关键行为：
 *   1) 未作答时点「下一题」不推进（不产生零内容试次）
 *   2) 拼音/作文空输入不提交，并给出提示
 *   3) duration_ms === 作答事件(select_option/commit)的 ts，不再包含看反馈的时间
 *   4) 连点「下一题」不会把下一题空提交
 *   5) 作文一次选 2 个话题，第二篇直接写第 2 个话题
 *   6) 完成后进入答谢页，17 题全部提交
 */
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.resolve(__dirname, '..');
const JS_DIR = path.join(ROOT, 'static', 'js');

// ── 最小 DOM 桩 ───────────────────────────────────────────
const registry = new Map();

class ClassList {
  constructor() { this.set = new Set(); }
  add(...cs) { cs.forEach((c) => this.set.add(c)); }
  remove(...cs) { cs.forEach((c) => this.set.delete(c)); }
  contains(c) { return this.set.has(c); }
  toggle(c) { if (this.set.has(c)) this.set.delete(c); else this.set.add(c); }
}

class Element {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.children = [];
    this.parentNode = null;
    this.style = {};
    this.dataset = {};
    this.classList = new ClassList();
    this._listeners = {};
    this._text = '';
    this._id = '';
    this.value = '';
    this.disabled = false;
    this.rows = 0;
    this.type = '';
    this.onclick = null;
    this.selectionStart = 0;
  }
  get id() { return this._id; }
  set id(v) { this._id = v; if (v) registry.set(v, this); }
  get className() { return [...this.classList.set].join(' '); }
  set className(v) { this.classList.set = new Set(String(v).split(/\s+/).filter(Boolean)); }
  get textContent() { return this._text; }
  set textContent(v) { this._text = String(v); this.children = []; }
  set innerHTML(v) { if (!v) this.children = []; }
  get innerHTML() { return ''; }
  appendChild(c) { this.children.push(c); c.parentNode = this; return c; }
  addEventListener(t, fn) { (this._listeners[t] = this._listeners[t] || []).push(fn); }
  removeEventListener(t, fn) {
    const arr = this._listeners[t] || [];
    const i = arr.indexOf(fn);
    if (i >= 0) arr.splice(i, 1);
  }
  dispatchEvent(type, extra) {
    const ev = Object.assign({ type, target: this, preventDefault() {} }, extra || {});
    for (const fn of (this._listeners[type] || []).slice()) fn(ev);
    if (type === 'click' && typeof this.onclick === 'function') this.onclick(ev);
  }
  click() { this.dispatchEvent('click'); }
  focus() {}
  querySelector(sel) { return collect(this, sel)[0] || null; }
  querySelectorAll(sel) { return collect(this, sel); }
}

function matches(el, sel) {
  if (sel.startsWith('.')) return el.classList.contains(sel.slice(1));
  const m = /^\[([\w-]+)="([^"]*)"\]$/.exec(sel);
  if (m) {
    const key = m[1];
    if (key.startsWith('data-')) {
      const prop = key.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      return el.dataset[prop] === m[2];
    }
  }
  return false;
}

function collect(root, sel) {
  const out = [];
  (function walk(node) {
    for (const child of node.children) {
      if (matches(child, sel)) out.push(child);
      walk(child);
    }
  })(root);
  return out;
}

const documentStub = {
  readyState: 'complete',
  documentElement: { lang: 'zh' },
  body: new Element('body'),
  _listeners: {},
  getElementById: (id) => registry.get(id) || null,
  createElement: (tag) => new Element(tag),
  querySelector: (sel) => collect(documentStub.body, sel)[0] || null,
  querySelectorAll: (sel) => collect(documentStub.body, sel),
  addEventListener(t, fn) { (this._listeners[t] = this._listeners[t] || []).push(fn); },
  removeEventListener(t, fn) {
    const arr = this._listeners[t] || [];
    const i = arr.indexOf(fn);
    if (i >= 0) arr.splice(i, 1);
  },
};

const perf = { t: 1000, now() { return this.t; } };
const tick = (ms) => { perf.t += ms; };

const store = {};
const localStorageStub = {
  getItem: (k) => (k in store ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: (k) => { delete store[k]; },
};

// ── 页面骨架（与 static/index.html 的 id 结构一致）────────
function buildDom() {
  const ids = [
    'loading', 'lang-grid', 'lang-feedback', 'btn-lang-next',
    'btn-start', 'level-a', 'level-b',
    'quiz-section', 'q-progress-text', 'q-progress-label', 'q-progress-bar',
    'quiz-card', 'stim-pinyin', 'stim-context', 'stim-prompt',
    'choices-block', 'choices-grid', 'btn-confirm-choice',
    'typing-block', 'typing-area', 'essay-info-container', 'confirm-hint',
    'btn-confirm-choice-typing', 'chars-tracker', 'feedback-panel', 'btn-next',
    'scr-lang', 'scr-welcome', 'scr-level', 'scr-quiz', 'scr-report',
    'scr-login', 'scr-account',
    'inp-login-code', 'btn-login', 'login-error', 'btn-login-back',
    'account-hello', 'account-code', 'inp-account-name', 'btn-save-name', 'account-tests',
    'account-setup-hint', 'btn-account-test', 'btn-account-practice',
    'btn-account-back', 'btn-logout',
    'btn-report-account', 'rpt-thanks',
  ];
  const screens = new Set(['scr-lang', 'scr-login', 'scr-welcome', 'scr-level', 'scr-quiz', 'scr-report', 'scr-account']);
  for (const id of ids) {
    const tag = id === 'typing-area' ? 'textarea'
      : id.startsWith('scr-') ? 'section' : id.startsWith('btn-') ? 'button' : 'div';
    const el = new Element(tag);
    el.id = id;
    if (id === 'btn-account-practice') el.disabled = true;  // 与 index.html 的 disabled 属性一致
    if (screens.has(id)) el.classList.add('screen');
    if (id === 'typing-area') el.classList.add('typing-area');
    documentStub.body.appendChild(el);
  }
  documentStub.getElementById('scr-lang').classList.add('active');
}

// ── 题库（从 data/questions 读取，模拟 /api/get_tasks 返回）──
const ORDER = [
  ['selection_radical', 3], ['pinyin_input', 3], ['selection_phonetic', 3],
  ['selection_context', 3], ['selection_graphic', 3], ['essay', 2],
];

function loadTasks(level) {
  const tasks = [];
  let id = 1;
  for (const [qtype, n] of ORDER) {
    const file = path.join(ROOT, 'data', 'questions', level, qtype, 'questions.json');
    const items = JSON.parse(fs.readFileSync(file, 'utf8'));
    for (let i = 0; i < n; i++) {
      const item = items[i];
      tasks.push({
        id: id++,
        question_type: qtype,
        target_word: item.target_word || '',
        stimulus_context: item.stimulus_context || item.title_i18n?.zh || '',
        prompt_i18n: item.prompt_i18n || {},
        data_json: item,
        level,
      });
    }
  }
  return tasks;
}

// ── 运行一次完整流程 ─────────────────────────────────────
async function run() {
  buildDom();

  const posted = [];
  const tasksByLevel = { hsk12: loadTasks('hsk12') };
  let loggedIn = false;
  let sessionSeq = 0;

  const stubUser = () => ({ id: 1, code: 'S001', display_name: 'FrontTest', level: 'hsk12' });
  const stubTests = () => [{
    session_id: 'sess-1', level: 'hsk12', answered: 17, correct: 15,
    last_at: '2026-11-30 19:00:00',
  }];

  const fetchStub = async (url, opts) => {
    if (url.startsWith('/api/session/init')) {
      sessionSeq += 1;
      return { ok: true, json: async () => ({ session_id: 'sess-' + sessionSeq }) };
    }
    if (url.startsWith('/api/get_tasks')) {
      const level = /level=([\w-]+)/.exec(url)[1];
      const tasks = tasksByLevel[level] || [];
      return { ok: true, json: async () => ({ tasks, total: tasks.length, level }) };
    }
    if (url === '/api/submit_trial') {
      posted.push(JSON.parse(opts.body));
      return { ok: true, json: async () => ({ status: 'ok' }) };
    }
    if (url === '/api/auth/me') {
      if (!loggedIn) return { ok: false, status: 401, json: async () => ({ error: 'not_logged_in' }) };
      return { ok: true, json: async () => ({ user: stubUser(), tests: stubTests() }) };
    }
    if (url === '/api/auth/code') {
      loggedIn = true;
      return { ok: true, json: async () => ({ status: 'ok', user: stubUser(), linked: true, tests: [] }) };
    }
    if (url === '/api/auth/link') {
      return { ok: true, json: async () => ({ status: 'ok', linked: true, tests: stubTests() }) };
    }
    if (url === '/api/auth/profile') {
      return { ok: true, json: async () => ({ status: 'ok', user: stubUser(), tests: [] }) };
    }
    if (url === '/api/auth/logout') {
      loggedIn = false;
      return { ok: true, json: async () => ({ status: 'ok' }) };
    }
    throw new Error('unexpected fetch: ' + url);
  };

  const sandbox = {
    window: null,
    document: documentStub,
    performance: perf,
    navigator: { userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) test' },
    localStorage: localStorageStub,
    fetch: fetchStub,
    console,
    setTimeout, clearTimeout, setInterval, clearInterval,
    Promise, JSON, Math, Date, Object, Array, String, Number, Error, RegExp,
    parseInt, parseFloat, isNaN,
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);

  for (const file of ['utils.js', 'i18n.js', 'auth.js', 'logger.js', 'screen-manager.js', 'question-engine.js', 'app.js']) {
    vm.runInContext(fs.readFileSync(path.join(JS_DIR, file), 'utf8'), sandbox, { filename: file });
  }

  const settle = () => new Promise((r) => setTimeout(r, 0));
  await settle(); await settle();

  const $ = (id) => registry.get(id);
  const click = (el) => { el.dispatchEvent('click'); };
  const assert = (cond, msg) => { if (!cond) throw new Error('断言失败：' + msg); };

  // 语言页 → 选英文 → 进入邀请码页
  assert($('scr-lang').classList.contains('active'), '应停在语言选择页');
  const enBtn = $('lang-grid').querySelector('[data-lang="en"]');
  assert(enBtn, '应生成语言按钮');
  click(enBtn);
  click($('btn-lang-next'));
  assert($('scr-login').classList.contains('active'), '未登录时应先进入邀请码页');

  // 输码登录 → 账户页
  $('inp-login-code').value = 'abcd-2345';
  click($('btn-login'));
  await settle(); await settle();
  assert($('scr-account').classList.contains('active'), '登录后应进入账户页');
  assert($('account-hello').textContent.includes('FrontTest'), '账户页应显示昵称');
  assert($('account-code').textContent.includes('S001'), '账户页应显示自己的邀请码');
  assert($('btn-account-test').disabled === false, '有昵称时应可开始测试');
  assert($('btn-account-practice').disabled === true, '练习按钮应暂时禁用');

  // 账户 → 开始测试 → 测试前说明 → 级别页
  click($('btn-account-test'));
  await settle(); await settle();
  assert($('scr-welcome').classList.contains('active'), '应进入测试前说明页');
  click($('btn-start'));
  assert($('scr-level').classList.contains('active'), '应进入级别选择页');

  // 选 A 级 → 拉题 → 开始
  click($('level-a'));
  await settle(); await settle();
  assert($('scr-quiz').classList.contains('active'), '应进入答题页');
  assert($('q-progress-text').textContent.startsWith('1 / 17'), '应为 17 题，当前 1');

  const tasks = tasksByLevel.hsk12;
  let chosenTopics = null;

  for (let idx = 0; idx < tasks.length; idx++) {
    const q = tasks[idx];
    tick(600); // 被试读题时间（同时越过 350ms 连点保护）

    // ① 未作答时点「下一题」：必须被拦住
    click($('btn-next'));
    assert($('q-progress-text').textContent.startsWith(`${idx + 1} / 17`),
      `第 ${idx + 1} 题未作答时不应推进`);

    if (q.question_type === 'selection_radical' || q.question_type === 'selection_phonetic'
        || q.question_type === 'selection_context' || q.question_type === 'selection_graphic') {
      const choiceBtns = $('choices-grid').querySelectorAll('.choice-btn');
      assert(choiceBtns.length === 4, '选择题应有 4 个选项');
      const targetBtn = choiceBtns.find((b) => b.children[1].textContent === q.target_word);
      assert(targetBtn, `第 ${idx + 1} 题应能找到正确选项 ${q.target_word}`);
      click(targetBtn);
      tick(500);
      click($('btn-confirm-choice'));
      assert($('btn-next').classList.contains('show') || $('btn-next').style.display !== 'none',
        '确认后应显示下一题按钮');
    } else if (q.question_type === 'pinyin_input') {
      // ② 空输入不能提交
      click($('btn-confirm-choice-typing'));
      let log = sandbox.CHLL.Logger.getLog();
      assert(!log.some((e) => e.event === 'commit'), '空输入不应产生 commit');
      assert($('confirm-hint').classList.contains('warn'), '空输入应给出提示');

      const ta = $('typing-area');
      ta.value = q.target_word;
      ta.dispatchEvent('input');
      tick(500);
      click($('btn-confirm-choice-typing'));
    } else if (q.question_type === 'essay') {
      const ta = $('typing-area');
      if (idx === tasks.length - 2) {
        // 第一篇：先选题（5 选 2）
        const cards = $('stim-context').querySelectorAll('.essay-topic-card');
        assert(cards.length === 5, '作文应显示 5 个话题');
        click(cards[0]);
        click(cards[1]);
        chosenTopics = [cards[0].children[1].textContent, cards[1].children[1].textContent];
        const confirmTopic = $('stim-context').querySelector('.essay-topic-confirm');
        assert(confirmTopic.disabled === false, '选满 2 个话题后确定按钮应可用');
        click(confirmTopic);
      }
      // ③ 空作文不能提交
      click($('btn-confirm-choice-typing'));
      let elog = sandbox.CHLL.Logger.getLog();
      assert(!elog.some((e) => e.event === 'commit'), '空作文不应产生 commit');

      ta.value = '我的周末很快乐，我和家人一起去公园玩，我们吃了很好吃的东西。';
      ta.dispatchEvent('input');
      tick(1200);
      click($('btn-confirm-choice-typing'));
      assert(sandbox.CHLL.Logger.getLog().some((e) => e.event === 'commit'),
        '非空作文应能提交');
    }

    tick(400);
    // ④ 连点「下一题」：第二次点击应被 350ms 保护挡住，不能把下一题空提交
    click($('btn-next'));
    click($('btn-next'));
    // 让提交（异步）完成并推进到下一题
    await settle(); await settle();
    if (idx < tasks.length - 1) {
      assert($('q-progress-text').textContent.startsWith(`${idx + 2} / 17`),
        `第 ${idx + 1} 题提交后应推进到第 ${idx + 2} 题`);
    }
  }

  await settle(); await settle();

  // ── 断言汇总 ──────────────────────────────────────────
  assert($('scr-report').classList.contains('active'), '完成后应进入答谢页');
  assert(posted.length === 17, `应提交 17 题，实际 ${posted.length}`);

  for (const payload of posted) {
    const log = payload.action_log;
    const answer = [...log].reverse().find((e) => e.event === 'select_option' || e.event === 'commit');
    assert(answer, `qid=${payload.question_id} 必须有作答事件`);
    assert(payload.duration_ms === answer.ts,
      `qid=${payload.question_id} duration_ms(${payload.duration_ms}) 应等于作答 ts(${answer.ts})`);
    if (answer.event === 'commit' && payload.question_id > 13) {
      assert(answer.text && answer.text.length > 0, '打字/作文的 commit 不能是空文本');
    }
  }

  const selectionPosts = posted.filter((p) => p.is_correct !== -1);
  assert(selectionPosts.every((p) => p.is_correct === 1), '全部选对时 is_correct 应均为 1');

  const essays = posted.slice(-2);
  assert(essays.every((p) => p.is_correct === -1), '作文 is_correct 应为 -1');
  const firstEssayTopics = essays[0].action_log.filter((e) => e.event === 'essay_topic_selected');
  const secondEssayTopics = essays[1].action_log.filter((e) => e.event === 'essay_topic_selected');
  assert(firstEssayTopics.length === 2, '第一篇应有 2 条选题事件');
  assert(secondEssayTopics.length === 0, '第二篇不应再记录选题事件（直接写第 2 个）');
  assert(essays[1].action_log.some((e) => e.event === 'stimulus_onset'), '第二篇应有 onset');
  assert(chosenTopics && chosenTopics.length === 2, '应记录到 2 个已选话题');

  assert(store.chll_pending_submissions === undefined, '不应有本地待补交数据');

  // ⑤ 答谢页 → 回我的账户（刷新测试记录）→ 再开一场应换新 session
  assert($('scr-report').classList.contains('active'), '完成后应停在答谢页');
  click($('btn-report-account'));
  await settle(); await settle();
  assert($('scr-account').classList.contains('active'), '应从答谢页回到账户页');
  assert($('account-tests').children.length === 1, '账户页应显示 1 条测试记录');

  const sessionBefore = sessionSeq;
  click($('btn-account-test'));
  await settle(); await settle();
  assert(sessionSeq === sessionBefore + 1, '每次开始测试都应申请新的 session');
  assert($('scr-welcome').classList.contains('active'), '第二场应进入测试前说明页');

  console.log('✅ 前端流程冒烟测试通过');
  console.log(`   17 题全流程（语言→邀请码→账户→测试→账户），duration_ms 均为作答时刻`);
  console.log(`   共申请 ${sessionSeq} 个 session（初始化 1 + 每场测试各 1）`);
}

run().catch((err) => {
  console.error('❌ ' + err.message);
  process.exit(1);
});
