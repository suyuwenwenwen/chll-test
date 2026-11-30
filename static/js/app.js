/* ============================================================
   app.js — Main application controller
   Chinese Character E-Writing Diagnostic System
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  const $ = NS.$;
  const i18n = NS.i18n;
  const screen = NS.ScreenManager;
  const engine = NS.QuestionEngine;
  const logger = NS.Logger;
  const auth = NS.Auth;

  // ── App State ───────────────────────────────────────────
  const state = {
    sessionId: null,
    participantName: '',
    language: 'zh',
    level: '',            // hsk12 / hsk34（被试在级别选择页选择）
    tasks: [],
    currentIdx: 0,
    isAdvancing: false,
    questionShownAt: 0,   // 当前题渲染完成的时刻，用于忽略残留/连点
    essayChosenTopics: [], // 作文选题池中已选的话题 id（两篇作文不重复）
  };

  // ── Offline-safe submission queue ───────────────────────
  // 网络失败时把单题数据暂存到 localStorage，下次打开页面自动补交
  const PENDING_KEY = 'chll_pending_submissions';

  function loadPending() {
    try { return JSON.parse(localStorage.getItem(PENDING_KEY) || '[]'); }
    catch (e) { return []; }
  }

  function savePending(list) {
    try { localStorage.setItem(PENDING_KEY, JSON.stringify(list)); }
    catch (e) { /* 存储不可用时忽略 */ }
  }

  async function flushPendingSubmissions() {
    const pending = loadPending();
    if (!pending.length) return;
    const remaining = [];
    for (const payload of pending) {
      try {
        await NS.apiPost('/api/submit_trial', payload);
        console.log(`[app] Flushed queued submission qid=${payload.question_id}`);
      } catch (e) {
        remaining.push(payload);
      }
    }
    savePending(remaining);
  }

  // ── Initialize ──────────────────────────────────────────
  async function init() {
    try {
      // 只初始化会话；题目在选完级别后再拉取（惰性），避免一次拉两套
      const sessResp = await NS.apiGet('/api/session/init');
      state.sessionId = sessResp.session_id;
      console.log('[app] Session:', state.sessionId);

      // Build language screen
      buildLangScreen();
      i18n.apply();

      // Attach event handlers
      attachGlobalHandlers();

      // 后台查询登录态（失败当未登录，不阻塞界面）
      auth.me().then(refreshAccountEntry).catch(() => {});
    } catch (err) {
      console.error('[app] Init error:', err);
      // Fallback: still show UI
      buildLangScreen();
      i18n.apply();
    } finally {
      // Hide loading overlay
      $('loading').style.display = 'none';
      // 后台补交之前因网络问题暂存的数据（不阻塞 UI）
      flushPendingSubmissions();
    }
  }

  // ── Language Screen ─────────────────────────────────────
  function setLangFeedback(nativeName) {
    // 反馈句模板取自所选语言的 i18n，如「选择 {lang} 进行测试」
    const el = $('lang-feedback');
    const text = i18n.t('lang_feedback').replace('{lang}', nativeName);
    el.textContent = text;
    el.classList.add('show');
  }

  function buildLangScreen() {
    const grid = $('lang-grid');
    grid.innerHTML = '';

    const languages = i18n.getLanguages();
    languages.forEach((l) => {
      const btn = document.createElement('button');
      btn.className = 'lang-btn';
      btn.dataset.lang = l.code;
      btn.textContent = l.nativeName;

      btn.addEventListener('click', () => {
        grid.querySelectorAll('.lang-btn').forEach((b) => b.classList.remove('selected'));
        btn.classList.add('selected');
        state.language = l.code;
        i18n.setLang(l.code);
        i18n.apply();
        setLangFeedback(l.nativeName);
        refreshAccountEntry();
      });

      grid.appendChild(btn);
    });

    // Pre-select Chinese and show its feedback immediately
    const zhBtn = grid.querySelector('[data-lang="zh"]');
    if (zhBtn) {
      zhBtn.classList.add('selected');
      setLangFeedback('中文');
    }

    // Next button (✅ icon)
    $('btn-lang-next').onclick = () => {
      screen.show('scr-welcome');
      i18n.apply();
      $('inp-name').focus();
    };

    // 邀请码入口：已登录直接进账户，否则进登录页
    $('btn-lang-practice').onclick = () => {
      if (auth.isLoggedIn()) {
        openAccount();
      } else {
        openLogin();
      }
    };

    refreshAccountEntry();
    screen.show('scr-lang');
  }

  // ── Account (invite code) ───────────────────────────────
  function refreshAccountEntry() {
    const link = $('btn-lang-practice');
    if (!link) return;
    link.textContent = auth.isLoggedIn() ? i18n.t('account_title') : i18n.t('lang_practice_link');
  }

  function authErrorText(res) {
    if (!res) return i18n.t('login_network');
    if (res.status === 429 || res.error === 'too_many_attempts') return i18n.t('login_too_many');
    if (res.error === 'network' || res.status === 0) return i18n.t('login_network');
    return i18n.t('login_invalid');
  }

  function setFieldError(id, text) {
    const el = $(id);
    if (!el) return;
    el.textContent = text || '';
    el.classList.remove('ok');
  }

  function openLogin() {
    $('inp-login-code').value = '';
    setFieldError('login-error', '');
    screen.show('scr-login');
    i18n.apply();
    $('inp-login-code').focus();
  }

  async function submitLogin() {
    const code = $('inp-login-code').value.trim();
    if (!code) {
      setFieldError('login-error', i18n.t('login_invalid'));
      return;
    }
    $('btn-login').disabled = true;
    const res = await auth.login(code);
    $('btn-login').disabled = false;
    if (!res.ok) {
      setFieldError('login-error', authErrorText(res));
      return;
    }
    openAccount();
  }

  function openAccount() {
    renderAccount();
    screen.show('scr-account');
    i18n.apply();
  }

  function renderAccount() {
    const user = auth.user();
    if (!user) return;

    const displayName = user.display_name || i18n.t('account_no_name');
    $('account-hello').textContent = i18n.t('account_hello').replace('{name}', displayName);
    $('inp-account-name').value = user.display_name || '';

    const box = $('account-tests');
    box.innerHTML = '';
    const tests = auth.tests() || [];
    if (!tests.length) {
      const empty = document.createElement('p');
      empty.className = 'account-empty';
      empty.textContent = i18n.t('account_no_test');
      box.appendChild(empty);
      return;
    }

    tests.forEach((test) => {
      const row = document.createElement('div');
      row.className = 'test-row';

      const level = document.createElement('span');
      level.className = 'test-level';
      level.textContent = test.level === 'hsk34' ? i18n.t('level_b_name') : i18n.t('level_a_name');

      const stat = document.createElement('span');
      stat.className = 'test-stat';
      stat.textContent = `${i18n.t('account_answered')} ${test.answered} · ${i18n.t('account_correct')} ${test.correct}`;

      const date = document.createElement('span');
      date.className = 'test-date';
      date.textContent = String(test.last_at || test.linked_at || '').slice(0, 10);

      row.appendChild(level);
      row.appendChild(stat);
      row.appendChild(date);
      box.appendChild(row);
    });
  }

  // ── Welcome Screen ──────────────────────────────────────
  function attachGlobalHandlers() {
    // Name input validation
    $('inp-name').addEventListener('input', () => {
      const name = $('inp-name').value.trim();
      $('btn-start').disabled = name.length === 0;
    });

    // Start button → （选填）邀请码 → 级别选择页
    $('btn-start').addEventListener('click', async () => {
      const name = $('inp-name').value.trim();
      if (!name) return;

      setFieldError('welcome-code-error', '');
      const code = $('inp-welcome-code').value.trim();

      if (code && !auth.isLoggedIn()) {
        $('btn-start').disabled = true;
        const res = await auth.login(code, {
          session_id: state.sessionId,
          display_name: name,
        });
        $('btn-start').disabled = false;
        if (!res.ok) {
          setFieldError('welcome-code-error', authErrorText(res));
          return;
        }
      } else if (auth.isLoggedIn()) {
        // 已登录：把这场（前测/后测）绑定到账户
        await auth.link(state.sessionId);
      }

      state.participantName = name;
      refreshAccountEntry();
      screen.show('scr-level');
      i18n.apply();
    });

    // Level selection → 拉取对应题库并开测
    $('level-a').addEventListener('click', () => loadTasksForLevel('hsk12'));
    $('level-b').addEventListener('click', () => loadTasksForLevel('hsk34'));

    // 登录页
    $('btn-login').addEventListener('click', submitLogin);
    $('inp-login-code').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        submitLogin();
      }
    });
    $('btn-login-back').addEventListener('click', () => {
      screen.show('scr-lang');
      i18n.apply();
      refreshAccountEntry();
    });

    // 账户页
    $('btn-account-back').addEventListener('click', () => {
      screen.show('scr-lang');
      i18n.apply();
      refreshAccountEntry();
    });
    $('btn-logout').addEventListener('click', async () => {
      await auth.logout();
      refreshAccountEntry();
      screen.show('scr-lang');
      i18n.apply();
    });
    $('btn-save-name').addEventListener('click', async () => {
      const name = $('inp-account-name').value.trim();
      if (!name) return;
      const ok = await auth.saveName(name);
      if (ok) renderAccount();
    });

    // 答谢页：用邀请码开通练习账户
    $('btn-report-activate').addEventListener('click', async () => {
      const code = $('inp-report-code').value.trim();
      const msg = $('report-activate-msg');
      msg.classList.remove('ok');
      if (!code) {
        msg.textContent = i18n.t('login_invalid');
        return;
      }
      $('btn-report-activate').disabled = true;
      const res = await auth.login(code, {
        session_id: state.sessionId,
        display_name: state.participantName,
      });
      $('btn-report-activate').disabled = false;
      if (!res.ok) {
        msg.textContent = authErrorText(res);
        return;
      }
      msg.textContent = i18n.t('report_activate_ok');
      msg.classList.add('ok');
      $('inp-report-code').value = '';
      $('btn-report-account').style.display = '';
      refreshAccountEntry();
    });

    // 答谢页开通成功后 → 进账户页
    $('btn-report-account').addEventListener('click', () => {
      openAccount();
    });
  }

  // ── Level Selection → Load tasks ─────────────────────────
  async function loadTasksForLevel(level) {
    $('loading').style.display = '';
    try {
      const resp = await NS.apiGet('/api/get_tasks?level=' + encodeURIComponent(level));
      state.tasks = resp.tasks;
      state.level = resp.level || level;
      console.log(`[app] Loaded ${state.tasks.length} tasks for ${state.level}`);
      startQuiz();
    } catch (err) {
      console.error('[app] load tasks error:', err);
    } finally {
      $('loading').style.display = 'none';
    }
  }

  // ── Quiz Flow ───────────────────────────────────────────
  function startQuiz() {
    state.currentIdx = 0;
    screen.show('scr-quiz');
    showCurrentQuestion();
  }

  async function showCurrentQuestion() {
    if (state.currentIdx >= state.tasks.length) {
      showReport();
      return;
    }

    const q = state.tasks[state.currentIdx];

    // Update progress
    updateProgress();

    // Clean up previous question
    engine.cleanup();

    // 在 render 之前设置题目元数据（renderEssay 内会读取 chosen 以确定写哪个话题）
    $('quiz-card').dataset.isLast = (state.currentIdx + 1 >= state.tasks.length) ? 'true' : 'false';
    $('quiz-card').dataset.chosen = JSON.stringify(state.essayChosenTopics);

    // 分区提示：一、客观题 / 二、作文题
    const secEl = $('quiz-section');
    if (q.question_type === 'essay') {
      secEl.textContent = i18n.t('quiz_section_essay');
      secEl.classList.add('essay');
    } else {
      secEl.textContent = i18n.t('quiz_section_objective');
      secEl.classList.remove('essay');
    }
    secEl.style.display = '';

    // Render question
    engine.render(q);

    // 记录本题可见时刻：此后极短时间内的「下一题」点击视为残留/连点，直接忽略
    state.questionShownAt = performance.now();

    // Set up next-button behavior for all question types
    // (always reassign so no stale handler survives from the previous question)
    $('btn-next').onclick = async () => {
      await submitAndAdvance(q);
    };
  }

  // 取「作答时刻」：选择题 = select_option，打字/作文 = commit。
  // 反应时必须取这一刻，而不是点「下一题」的时刻（后者还包含看反馈的时间）。
  function findAnswerEvent(actionLog) {
    for (let i = actionLog.length - 1; i >= 0; i--) {
      const e = actionLog[i];
      if (e.event === 'select_option' || e.event === 'commit') return e;
    }
    return null;
  }

  async function submitAndAdvance(q) {
    if (state.isAdvancing) {
      return;
    }

    // 守卫 1：题目刚渲染完的短时间内忽略点击（连点会落到下一题的按钮上）
    if (performance.now() - state.questionShownAt < 350) {
      return;
    }

    // Get the final log
    const actionLog = logger.getFinalLog();

    // 守卫 2：没有作答事件就不允许推进（避免产生零内容试次）
    const answerEvent = findAnswerEvent(actionLog);
    if (!answerEvent) {
      return;
    }

    state.isAdvancing = true;

    const durationMs = typeof answerEvent.ts === 'number' ? answerEvent.ts : logger.getTs();

    // 正确性：直接取作答事件的判定（作文无对错，记 -1）
    let isCorrect = -1;
    if (q.question_type !== 'essay') {
      isCorrect = answerEvent.is_correct ? 1 : 0;
    }

    // 作文：一次记录本场选定的两个话题（按 order；第二道作文直接写第 2 个）
    if (q.question_type === 'essay') {
      const topicEvs = actionLog
        .filter((e) => e.event === 'essay_topic_selected')
        .sort((a, b) => (a.order || 1) - (b.order || 1));
      if (topicEvs.length >= 2) {
        state.essayChosenTopics = topicEvs.slice(0, 2).map((e) => e.topic_id);
      }
    }

    const payload = {
      session_id: state.sessionId,
      question_id: q.id,
      participant_name: state.participantName,
      user_language: state.language,
      test_level: state.level,
      action_log: actionLog,
      is_correct: isCorrect,
      duration_ms: durationMs,
      is_last_trial: state.currentIdx + 1 >= state.tasks.length,
    };

    // Submit with retries; on persistent failure, queue locally (flushed next load)
    let submitted = false;
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        await NS.apiPost('/api/submit_trial', payload);
        submitted = true;
        break;
      } catch (err) {
        console.error(`[app] Submit error (attempt ${attempt + 1}):`, err);
        if (attempt < 2) {
          await new Promise((resolve) => setTimeout(resolve, 800 * (attempt + 1)));
        }
      }
    }
    if (submitted) {
      console.log(`[app] Submitted ${q.id}: correct=${isCorrect}, duration=${durationMs}ms`);
    } else {
      console.warn(`[app] Queued ${q.id} locally (network unavailable)`);
      const pending = loadPending();
      pending.push(payload);
      savePending(pending);
    }

    // Advance to next question
    advanceQuestion();
  }

  function advanceQuestion() {
    state.currentIdx++;
    state.isAdvancing = false;
    showCurrentQuestion();
  }

  function updateProgress() {
    const total = state.tasks.length;
    const idx = state.currentIdx;

    $('q-progress-text').textContent = (idx + 1) + ' ' + i18n.t('of') + ' ' + total;
    $('q-progress-label').textContent = i18n.t('progress_label');

    const pct = ((idx + 1) / total) * 100;
    $('q-progress-bar').style.width = pct + '%';
  }

  // ── Report Screen ───────────────────────────────────────
  // 只显示所选语言的答谢语（不展示分数，避免对被试产生反馈效应）
  function showReport() {
    screen.show('scr-report');
    i18n.apply();

    const thankYouEl = $('rpt-thanks');
    thankYouEl.textContent = i18n.t('report_thank_you');

    // 已绑定的被试不再显示开通入口；未绑定的显示邀请码开通框
    const box = $('report-activate');
    if (auth.isLoggedIn()) {
      box.style.display = 'none';
    } else {
      box.style.display = '';
      $('inp-report-code').value = '';
      $('btn-report-account').style.display = 'none';
      const msg = $('report-activate-msg');
      msg.textContent = '';
      msg.classList.remove('ok');
    }
  }

  // ── Boot ────────────────────────────────────────────────
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(window.CHLL);
