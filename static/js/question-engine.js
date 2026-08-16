/* ============================================================
   question-engine.js — Render & manage different question types
   Chinese Character E-Writing Diagnostic System
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  const $ = NS.$;
  const i18n = NS.i18n;

  // ── Stimulus translation ────────────────────────────────
  // 在中文题干下方追加对应语言的翻译（与中文同等形式，平实显示不强调）。
  function renderStimulusTranslation(q, contextEl) {
    const data = q.data_json || {};
    const lang = i18n.getLang();
    if (lang === 'zh') return; // 中文界面无需翻译
    const trans = (data.stimulus_i18n || {})[lang] || (data.stimulus_i18n || {}).en || '';
    if (!trans) return;
    const div = document.createElement('div');
    div.className = 'stimulus-translation';
    div.textContent = trans;
    contextEl.appendChild(div);
  }

  // ── Build selection question UI (T1, T3, T4, T5) ────────
  function renderSelection(q) {
    const data = q.data_json || {};
    const options = data.options || [];
    const labels = ['A', 'B', 'C', 'D'];

    // Show stimulus
    const contextEl = $('stim-context');
    contextEl.textContent = q.stimulus_context;
    contextEl.style.display = '';
    renderStimulusTranslation(q, contextEl);

    const promptEl = $('stim-prompt');
    promptEl.textContent = i18n.get(q.prompt_i18n);
    promptEl.style.display = '';

    // Hide pinyin & typing area
    $('stim-pinyin').style.display = 'none';
    NS.hide('typing-block');
    NS.hide('chars-tracker');
    NS.hide('feedback-panel');
    NS.hide('btn-next');

    // Show choices
    const grid = $('choices-grid');
    grid.innerHTML = '';
    const confirmBtn = $('btn-confirm-choice');
    confirmBtn.classList.remove('show');
    confirmBtn.style.display = 'none';

    let previewIdx = -1;

    options.forEach((opt, i) => {
      const btn = document.createElement('button');
      btn.className = 'choice-btn';

      const label = document.createElement('span');
      label.className = 'choice-label';
      label.textContent = labels[i];  // Fixed A/B/C/D, content shuffled

      const char = document.createElement('span');
      char.className = 'choice-char';
      char.textContent = opt.char;

      btn.appendChild(label);
      btn.appendChild(char);

      btn.addEventListener('click', () => {
        if (previewIdx === i) return; // already selected

        if (previewIdx >= 0) {
          // Change from previous
          NS.Logger.recordChange(previewIdx, i, options[previewIdx].char, opt.char);
          grid.children[previewIdx].classList.remove('preview');
        } else {
          // First preview
          NS.Logger.recordPreview(i, opt.char);
        }

        previewIdx = i;
        btn.classList.add('preview');
        confirmBtn.style.display = '';
        confirmBtn.classList.add('show');
        confirmBtn.focus();
      });

      grid.appendChild(btn);
    });

    // Confirm button
    confirmBtn.textContent = i18n.t('confirm_btn');
    confirmBtn.onclick = () => {
      if (previewIdx < 0) return;
      const selected = options[previewIdx];
      const isCorrect = selected.is_target === true;

      NS.Logger.recordSelect(previewIdx, isCorrect, selected.char);

      // Disable further clicks
      grid.querySelectorAll('.choice-btn').forEach((b) => (b.style.pointerEvents = 'none'));
      confirmBtn.classList.remove('show');

      // Show feedback
      showFeedbackSingle(isCorrect, q.target_word, selected.char, options);
      showNextButton();
    };

    $('choices-block').style.display = '';

    // Enter key to confirm
    const onEnter = (e) => {
      if (e.key === 'Enter' && previewIdx >= 0 && confirmBtn.classList.contains('show')) {
        confirmBtn.click();
      }
    };
    document.addEventListener('keydown', onEnter, { once: false });
    // Store cleanup ref
    $('choices-block')._enterHandler = onEnter;
  }

  function cleanupSelection() {
    const block = $('choices-block');
    if (block && block._enterHandler) {
      document.removeEventListener('keydown', block._enterHandler);
      block._enterHandler = null;
    }
  }

  // ── Build typing question UI (T2) ───────────────────────
  function renderPinyinInput(q) {
    const data = q.data_json || {};

    // Show pinyin if enabled
    if (data.show_pinyin && data.stimulus_pinyin) {
      const pinyinEl = $('stim-pinyin');
      pinyinEl.textContent = data.stimulus_pinyin;
      pinyinEl.style.display = '';
    } else {
      $('stim-pinyin').style.display = 'none';
    }

    // Show context
    const contextEl = $('stim-context');
    contextEl.textContent = q.stimulus_context;
    contextEl.style.display = '';
    renderStimulusTranslation(q, contextEl);

    // Show prompt
    const promptEl = $('stim-prompt');
    promptEl.textContent = i18n.get(q.prompt_i18n);
    promptEl.style.display = '';

    // Hide selection UI
    NS.hide('choices-block');
    NS.hide('feedback-panel');
    NS.hide('btn-next');

    // Show typing area
    NS.show('typing-block');
    const ta = $('typing-area');
    ta.value = '';
    ta.focus();
    ta._questionTarget = q.target_word;

    // Reset character tracker for typing tasks
    renderCharTracker(q.target_word.length);

    // Show confirm hint
    const hint = $('confirm-hint');
    hint.textContent = i18n.t('confirm_hint');
    hint.classList.add('show');

    // Confirm button for typing
    const confirmBtn = $('btn-confirm-choice-typing');
    confirmBtn.textContent = i18n.t('confirm_btn');
    confirmBtn.classList.add('show');
    confirmBtn.style.display = '';

    confirmBtn.onclick = () => {
      submitTypingAnswer(q);
    };

    // Ctrl+Enter to submit
    const onCtrlEnter = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        submitTypingAnswer(q);
      }
    };
    document.addEventListener('keydown', onCtrlEnter);
    ta._ctrlEnterHandler = onCtrlEnter;

    // Attach logger
    NS.Logger.detach();
    NS.Logger.attachTyping(ta);

    // Update char tracker on input (replace any leftover handler)
    if (ta._charTrackerHandler) {
      ta.removeEventListener('input', ta._charTrackerHandler);
    }
    ta._charTrackerHandler = () => {
      updateCharTracker(ta.value, q.target_word);
    };
    ta.addEventListener('input', ta._charTrackerHandler);
  }

  function submitTypingAnswer(q) {
    const ta = $('typing-area');
    const userText = ta.value.trim();
    const target = q.target_word;
    const isCorrect = userText === target;

    NS.Logger.recordCommit(userText, isCorrect, target);

    // Disable further typing
    ta.disabled = true;
    ta.style.background = '#f5f5f5';
    NS.hide('btn-confirm-choice-typing');
    $('confirm-hint').classList.remove('show');

    // Cleanup listeners
    if (ta._ctrlEnterHandler) {
      document.removeEventListener('keydown', ta._ctrlEnterHandler);
    }
    NS.Logger.detach();

    showFeedbackSingle(isCorrect, target, userText, null);
    showNextButton();
  }

  // ── Build essay UI (T6): pick 2 topics → write ────────
  function renderEssay(q) {
    const data = q.data_json || {};
    const topics = data.topics || [];
    const contextEl = $('stim-context');
    contextEl.innerHTML = '';

    // 已选话题（一次选 2 个；第二篇作文直接写第 2 个）
    let chosen = [];
    try { chosen = JSON.parse($('quiz-card').dataset.chosen || '[]'); } catch (e) { chosen = []; }

    // 已一次选定 2 个话题 → 第二篇作文：直接写第 2 个（不再显示选题界面）
    if (chosen.length === 2) {
      const second = topics.find((t) => t.id === chosen[1]);
      if (second) {
        startEssayWriting(q, second, contextEl);
        return;
      }
    }

    // 选题阶段：隐藏写作区与其余 UI
    $('stim-pinyin').style.display = 'none';
    NS.hide('choices-block');
    NS.hide('feedback-panel');
    NS.hide('btn-next');
    NS.hide('typing-block');
    NS.hide('essay-info-container');
    NS.hide('btn-confirm-choice-typing');
    const promptEl = $('stim-prompt');
    promptEl.style.display = 'none';

    // 前导语（突出“两个”）
    const lead = document.createElement('div');
    lead.className = 'essay-topic-lead';
    lead.textContent = i18n.t('essay_topic_lead');
    contextEl.appendChild(lead);

    // 标题
    const header = document.createElement('div');
    header.className = 'essay-topic-header';
    header.textContent = i18n.t('essay_topic_title');
    contextEl.appendChild(header);

    // 已选计数（突出 2）
    const countEl = document.createElement('div');
    countEl.className = 'essay-topic-count';
    countEl.textContent = i18n.t('essay_topic_count') + ' 0 / 2';
    contextEl.appendChild(countEl);

    // 选题卡片（多选，最多 2 个）
    const selected = [];
    const grid = document.createElement('div');
    grid.className = 'essay-topics';
    topics.forEach((topic) => {
      const card = document.createElement('button');
      card.type = 'button';
      card.className = 'essay-topic-card';
      const emoji = document.createElement('span');
      emoji.className = 'essay-topic-emoji';
      emoji.textContent = topic.emoji || '📝';
      const title = document.createElement('span');
      title.className = 'essay-topic-title';
      title.textContent = i18n.get(topic.title_i18n || {});
      card.appendChild(emoji);
      card.appendChild(title);
      card.addEventListener('click', () => {
        const idx = selected.indexOf(topic.id);
        if (idx >= 0) {
          selected.splice(idx, 1);
          card.classList.remove('selected');
        } else {
          if (selected.length >= 2) return; // 最多选 2 个
          selected.push(topic.id);
          card.classList.add('selected');
        }
        countEl.textContent = i18n.t('essay_topic_count') + ' ' + selected.length + ' / 2';
        needEl.style.display = selected.length < 2 ? '' : 'none';
        confirmBtn.disabled = selected.length < 2;
        if (selected.length === 2) confirmBtn.focus();
      });
      grid.appendChild(card);
    });
    contextEl.appendChild(grid);

    // “请选满 2 个”提示
    const needEl = document.createElement('div');
    needEl.className = 'essay-topic-need2';
    needEl.textContent = i18n.t('essay_topic_need2');
    contextEl.appendChild(needEl);

    // 确定按钮（选满 2 个才可用）
    const confirmBtn = document.createElement('button');
    confirmBtn.type = 'button';
    confirmBtn.className = 'btn btn-primary essay-topic-confirm';
    confirmBtn.textContent = i18n.t('essay_topic_confirm');
    confirmBtn.disabled = true;
    confirmBtn.addEventListener('click', () => {
      if (selected.length < 2) return;
      // 统一记录两个选题事件（order 1 / 2）
      const t1 = topics.find((t) => t.id === selected[0]);
      const t2 = topics.find((t) => t.id === selected[1]);
      if (t1) NS.Logger.recordEssayTopic(t1.id, i18n.get(t1.title_i18n || {}), 1);
      if (t2) NS.Logger.recordEssayTopic(t2.id, i18n.get(t2.title_i18n || {}), 2);
      // 进入写作第 1 个
      if (t1) startEssayWriting(q, t1, contextEl);
    });
    contextEl.appendChild(confirmBtn);
    contextEl.style.display = '';
  }

  // 进入所选话题的写作阶段（选题事件已在“确定”时统一记录）
  function startEssayWriting(q, topic, contextEl) {
    // 清空选题界面
    contextEl.innerHTML = '';

    // 场景（中文在上，翻译在下）
    const scenarioDiv = document.createElement('div');
    scenarioDiv.className = 'essay-scenario';
    const scenarioZh = (topic.scenario_i18n || {}).zh || i18n.get(topic.scenario_i18n || {});
    scenarioDiv.textContent = scenarioZh;
    contextEl.appendChild(scenarioDiv);
    const lang = i18n.getLang();
    if (lang !== 'zh') {
      const trans = (topic.scenario_i18n || {})[lang] || (topic.scenario_i18n || {}).en || '';
      if (trans) {
        const transDiv = document.createElement('div');
        transDiv.className = 'stimulus-translation essay-translation';
        transDiv.textContent = trans;
        contextEl.appendChild(transDiv);
      }
    }

    // 提示词（含中文对应，多语言）
    const hintsEl = document.createElement('div');
    hintsEl.className = 'essay-hints';
    hintsEl.textContent = i18n.t('essay_hint_label') + ' ' + i18n.get(topic.hints_i18n || {});
    contextEl.appendChild(hintsEl);

    // 引导语
    const promptEl = $('stim-prompt');
    promptEl.textContent = i18n.get(topic.prompt_i18n || {});
    promptEl.style.display = '';

    // 显示写作区
    NS.show('typing-block');
    const ta = $('typing-area');
    ta.value = '';
    ta.rows = 8;
    ta.style.minHeight = '160px';
    ta.focus();

    // Essay info bar（计时上限来自题目级 time_limit_seconds）
    const data = q.data_json || {};
    showEssayInfo(data);
    updateEssayWordCount();

    // Timer
    const timeLimit = data.time_limit_seconds || 480;
    let timeLeft = timeLimit;
    let timerInterval = null;

    const updateTimer = () => {
      const mins = Math.floor(timeLeft / 60);
      const secs = timeLeft % 60;
      const timerEl = $('essay-timer');
      timerEl.textContent = mins + ':' + String(secs).padStart(2, '0');
      if (timeLeft <= 60) {
        timerEl.classList.add('urgent');
      }
    };

    const startTimer = () => {
      updateTimer();
      timerInterval = setInterval(() => {
        timeLeft--;
        updateTimer();
        if (timeLeft <= 0) {
          clearInterval(timerInterval);
          submitEssay(q);
        }
      }, 1000);
    };

    // Word count (replace any leftover handler)
    if (ta._wordCountHandler) {
      ta.removeEventListener('input', ta._wordCountHandler);
    }
    ta._wordCountHandler = updateEssayWordCount;
    ta.addEventListener('input', ta._wordCountHandler);

    // Submit button
    const confirmBtn = $('btn-confirm-choice-typing');
    confirmBtn.textContent = i18n.t('essay_submit');
    confirmBtn.classList.add('show');
    confirmBtn.style.display = '';
    confirmBtn.onclick = () => {
      clearInterval(timerInterval);
      submitEssay(q);
    };

    // Ctrl+Enter
    const onCtrlEnter = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        clearInterval(timerInterval);
        submitEssay(q);
      }
    };
    document.addEventListener('keydown', onCtrlEnter);
    ta._ctrlEnterHandler = onCtrlEnter;

    // Attach logger
    NS.Logger.detach();
    NS.Logger.attachTyping(ta);

    startTimer();

    // Store cleanup refs
    ta._essayTimer = timerInterval;
    ta._essayData = data;
  }

  function showEssayInfo(data) {
    const info = document.createElement('div');
    info.className = 'essay-info';
    info.innerHTML = `
      <span class="essay-word-count" id="essay-word-count">0 ${i18n.t('essay_chars')}</span>
      <span class="essay-timer" id="essay-timer"></span>
    `;
    const container = $('essay-info-container');
    container.innerHTML = '';
    container.appendChild(info);
    container.style.display = '';
  }

  function updateEssayWordCount() {
    const ta = $('typing-area');
    const countEl = $('essay-word-count');
    if (!ta || !countEl) return;
    const count = NS.countChinese(ta.value);
    countEl.textContent = count + ' ' + i18n.t('essay_chars');
  }

  function submitEssay(q) {
    const ta = $('typing-area');
    const userText = ta.value.trim();

    // Record the final commit
    NS.Logger.recordCommit(userText, null, '');

    // Disable
    ta.disabled = true;
    ta.style.background = '#f5f5f5';
    NS.hide('btn-confirm-choice-typing');
    $('essay-info-container').style.display = 'none';

    // Cleanup
    if (ta._ctrlEnterHandler) {
      document.removeEventListener('keydown', ta._ctrlEnterHandler);
    }
    if (ta._essayTimer) {
      clearInterval(ta._essayTimer);
    }
    NS.Logger.detach();

    // Show submitted message（作文不一定最后一题：还有下一题时显示中性提示）
    const promptEl = $('stim-prompt');
    const isLast = $('quiz-card').dataset.isLast === 'true';
    promptEl.textContent = '✓ ' + (isLast ? i18n.t('task_complete_desc') : i18n.t('essay_submitted'));
    promptEl.style.display = '';

    showNextButton();
  }

  // ── Char tracker ────────────────────────────────────────
  function renderCharTracker(count) {
    const tracker = $('chars-tracker');
    tracker.innerHTML = '';
    for (let i = 0; i < count; i++) {
      const slot = document.createElement('div');
      slot.className = 'char-slot';
      slot.id = 'char-slot-' + i;
      tracker.appendChild(slot);
    }
    tracker.style.display = '';
  }

  function updateCharTracker(value, target) {
    const chars = NS.extractChinese(value);
    for (let i = 0; i < target.length; i++) {
      const slot = $('char-slot-' + i);
      if (!slot) continue;
      if (i < chars.length) {
        slot.textContent = chars[i];
        slot.classList.add('filled');
        if (chars[i] !== target[i]) {
          slot.classList.add('wrong');
        } else {
          slot.classList.remove('wrong');
        }
      } else {
        slot.textContent = '';
        slot.classList.remove('filled', 'wrong');
      }
    }
  }

  // ── Feedback ────────────────────────────────────────────
  function showFeedbackSingle(isCorrect, targetWord, userAnswer, options) {
    const panel = $('feedback-panel');
    panel.innerHTML = '';
    // 清掉 resetUI 设置的内联 display:none（内联样式优先级高于 .show 类）
    panel.style.display = '';

    const row = document.createElement('div');
    row.className = 'fb-row';

    const icon = document.createElement('span');
    icon.className = 'fb-icon ' + (isCorrect ? 'ok' : 'err');
    icon.textContent = isCorrect ? '✓' : '✗';

    const target = document.createElement('span');
    target.className = 'fb-target';
    target.textContent = targetWord;

    const user = document.createElement('span');
    user.className = 'fb-user';
    user.textContent = userAnswer || '（空）';

    row.appendChild(icon);
    row.appendChild(target);
    row.appendChild(user);
    panel.appendChild(row);
    panel.classList.add('show');
  }

  function showNextButton() {
    const btn = $('btn-next');
    btn.style.display = '';  // Reset inline display:none from NS.hide()
    btn.textContent = i18n.t('next_btn');
    btn.classList.add('show');
  }

  // ── Public API ──────────────────────────────────────────
  NS.QuestionEngine = {
    /** Render a question based on its type */
    render: (q) => {
      // Reset UI first
      resetUI();

      // Set question type for stimulus block
      $('quiz-card').dataset.questionType = q.question_type;

      // Start logger
      NS.Logger.start();
      NS.Logger.setStimulus(q.stimulus_context || q.target_word);

      const type = q.question_type;

      if (['selection_radical', 'selection_phonetic', 'selection_context', 'selection_graphic'].includes(type)) {
        cleanupSelection();
        renderSelection(q);
      } else if (type === 'pinyin_input') {
        cleanupSelection();
        renderPinyinInput(q);
      } else if (type === 'essay') {
        cleanupSelection();
        renderEssay(q);
      }
    },

    /** Submit current typing answer programmatically */
    submitTyping: (q) => {
      if (q.question_type === 'essay') {
        submitEssay(q);
      } else {
        submitTypingAnswer(q);
      }
    },

    /** Cleanup everything for current question */
    cleanup: () => {
      cleanupSelection();
      NS.Logger.detach();
      // Remove keyboard listeners attached to document
      const ta = $('typing-area');
      if (ta) {
        if (ta._ctrlEnterHandler) {
          document.removeEventListener('keydown', ta._ctrlEnterHandler);
        }
        if (ta._essayTimer) {
          clearInterval(ta._essayTimer);
        }
        if (ta._charTrackerHandler) {
          ta.removeEventListener('input', ta._charTrackerHandler);
        }
        if (ta._wordCountHandler) {
          ta.removeEventListener('input', ta._wordCountHandler);
        }
        ta.disabled = false;
        ta.style.background = '';
        ta.rows = 3;
        ta.style.minHeight = '80px';
        ta.value = '';
      }
      // Reset trailing refs
      const confirmBtn1 = $('btn-confirm-choice');
      const confirmBtn2 = $('btn-confirm-choice-typing');
      if (confirmBtn1) {
        confirmBtn1.classList.remove('show');
        confirmBtn1.onclick = null;
        confirmBtn1.style.display = 'none';
      }
      if (confirmBtn2) {
        confirmBtn2.classList.remove('show');
        confirmBtn2.onclick = null;
        confirmBtn2.style.display = 'none';
      }
    },

    /** Get logger instance */
    getLogger: () => NS.Logger,
  };

  // ── Internal helpers ────────────────────────────────────
  function resetUI() {
    NS.hide('choices-block');
    NS.hide('typing-block');
    NS.hide('chars-tracker');
    NS.hide('feedback-panel');
    NS.hide('btn-next');
    $('stim-pinyin').style.display = 'none';
    NS.hide('essay-info-container');
    NS.hide('btn-confirm-choice');
    NS.hide('btn-confirm-choice-typing');
    $('confirm-hint').classList.remove('show');
    $('stim-context').textContent = '';
    $('stim-context').style.display = 'none';
    $('stim-prompt').textContent = '';
    $('stim-prompt').style.display = 'none';
  }
})(window.CHLL);
