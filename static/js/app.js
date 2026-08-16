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

  // ── App State ───────────────────────────────────────────
  const state = {
    sessionId: null,
    participantName: '',
    language: 'zh',
    level: '',            // hsk12 / hsk34（被试在级别选择页选择）
    tasks: [],
    currentIdx: 0,
    results: [], // { questionId, actionLog, isCorrect, durationMs }
    isAdvancing: false,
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
    $('btn-lang-next').addEventListener('click', () => {
      screen.show('scr-welcome');
      i18n.apply();
      $('inp-name').focus();
    });

    screen.show('scr-lang');
  }

  // ── Welcome Screen ──────────────────────────────────────
  function attachGlobalHandlers() {
    // Name input validation
    $('inp-name').addEventListener('input', () => {
      const name = $('inp-name').value.trim();
      $('btn-start').disabled = name.length === 0;
    });

    // Start button → 进入级别选择页
    $('btn-start').addEventListener('click', () => {
      const name = $('inp-name').value.trim();
      if (!name) return;
      state.participantName = name;
      screen.show('scr-level');
      i18n.apply();
    });

    // Level selection → 拉取对应题库并开测
    $('level-a').addEventListener('click', () => loadTasksForLevel('hsk12'));
    $('level-b').addEventListener('click', () => loadTasksForLevel('hsk34'));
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
    state.results = [];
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

    // Set up next-button behavior for all question types
    // (always reassign so no stale handler survives from the previous question)
    $('btn-next').onclick = async () => {
      await submitAndAdvance(q);
    };
  }

  async function submitAndAdvance(q) {
    if (state.isAdvancing) {
      return;
    }
    state.isAdvancing = true;

    // Get the final log
    const actionLog = logger.getFinalLog();
    const durationMs = logger.getTs();
    const analysisSummary = actionLog.find((e) => e.event === 'analysis_summary') || {
      counts: {},
      markers: [],
    };

    // Determine correctness
    let isCorrect = -1; // default for essay
    if (q.question_type !== 'essay') {
      // Find the last select_option or commit event
      for (let i = actionLog.length - 1; i >= 0; i--) {
        const e = actionLog[i];
        if (e.event === 'select_option') {
          isCorrect = e.is_correct ? 1 : 0;
          break;
        }
        if (e.event === 'commit') {
          isCorrect = e.is_correct ? 1 : 0;
          break;
        }
      }
    }

    // Store result
    state.results.push({
      questionId: q.id,
      questionType: q.question_type,
      targetWord: q.target_word,
      actionLog: actionLog,
      analysisSummary: analysisSummary,
      isCorrect: isCorrect,
      durationMs: durationMs,
    });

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
  }

  // ── Boot ────────────────────────────────────────────────
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(window.CHLL);
