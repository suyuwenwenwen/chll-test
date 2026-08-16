/* ============================================================
   logger.js — FlexKeyLogger: keystroke & modification logger
   Chinese Character E-Writing Diagnostic System
   ============================================================
   
   Records all keyboard, composition, and input events with
   millisecond timestamps relative to stimulus onset.
   
   Also attaches to: click events, selection events (preview/change/select)

   Event types recorded:
   - stimulus_onset
   - keydown (with composing flag + caret position)
   - compositionstart / compositionupdate / compositionend
   - input (textarea value snapshot)
   - click (caret position)
   - preview_option / change_option / select_option (selection questions)
   - modification_summary (post-processing marker)
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  // ── Logger State ────────────────────────────────────────
  let log = [];
  let onsetTime = 0;
  let attachedElements = [];
  let cleanupFns = [];
  let lastBeforeInput = null;

  // ── Helpers ─────────────────────────────────────────────
  function ts() {
    return Math.round(performance.now() - onsetTime);
  }

  // 识别设备平台：iOS/安卓在 IME 组合文本暴露上差异巨大（iOS 可读拼音，安卓只能读到汉字）
  function detectPlatform() {
    const ua = navigator.userAgent || '';
    if (/iPhone|iPad|iPod/i.test(ua)) return 'ios';
    if (/Android/i.test(ua)) return 'android';
    if (/Windows/i.test(ua)) return 'windows';
    if (/Macintosh|Mac OS/i.test(ua)) return 'mac';
    return 'unknown';
  }

  function isComposing() {
    // Check composition state from the active textarea
    const ta = document.querySelector('.typing-area');
    return ta ? !!ta._composing : false;
  }

  function getCaretPos(el) {
    if (el && (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT')) {
      return el.selectionStart || 0;
    }
    return 0;
  }

  // ── Event handlers for typing ───────────────────────────
  function onKeydown(e) {
    const ta = e.target;
    log.push({
      event: 'keydown',
      key: e.key,
      code: e.code,          // iOS 虚拟键盘可给出 KeyX 等；安卓触摸键盘通常为 Unidentified
      composing: isComposing(),
      caretPos: getCaretPos(ta),
      ts: ts(),
    });
  }

  function onCompositionStart(e) {
    const ta = e.target;
    ta._composing = true;
    log.push({
      event: 'compositionstart',
      caretPos: getCaretPos(ta),
      ts: ts(),
    });
  }

  function onCompositionUpdate(e) {
    log.push({
      event: 'compositionupdate',
      data: e.data,
      ts: ts(),
    });
  }

  function onCompositionEnd(e) {
    const ta = e.target;
    log.push({
      event: 'compositionend',
      data: e.data,
      caretPos: getCaretPos(ta),
      ts: ts(),
    });

    // Reset composing flag after a microtask (compositionend fires
    // before the input event, so we delay clearing the flag)
    Promise.resolve().then(() => {
      ta._composing = false;
    });
  }

  function onInput(e) {
    const ta = e.target;
    const value = ta.value;
    const caretPos = getCaretPos(ta);
    const prevValue = log.length > 0 ? log[log.length - 1].value : '';

    if (typeof prevValue === 'string' && prevValue.length > value.length && lastBeforeInput && lastBeforeInput.startsWith('delete')) {
      const deletedLen = prevValue.length - value.length;
      if (deletedLen >= 2) {
        log.push({
          event: 'modification_marker',
          type: 'TypeD',
          description: '整词重打',
          deletedLen,
          caretPos,
          ts: ts(),
        });
      }
    }

    log.push({
      event: 'input',
      value,
      caretPos,
      ts: ts(),
    });
    lastBeforeInput = null;
  }

  function onBeforeInput(e) {
    const ta = e.target;
    lastBeforeInput = e.inputType;
    log.push({
      event: 'beforeinput',
      inputType: e.inputType,
      data: e.data,          // iOS: 组合期=拼音；安卓: 直接提交的汉字片段（逐词输入轨迹）
      composing: e.isComposing,
      value: ta.value,
      caretPos: getCaretPos(ta),
      ts: ts(),
    });
  }

  function onSelectionChange() {
    const ta = document.querySelector('.typing-area');
    if (!ta) return;
    log.push({
      event: 'selectionchange',
      caretPos: getCaretPos(ta),
      ts: ts(),
    });
  }

  function onClick(e) {
    const ta = document.querySelector('.typing-area');
    if (!ta) return;
    // Small delay to let the cursor actually move
    setTimeout(() => {
      log.push({
        event: 'click',
        caretPos: getCaretPos(ta),
        ts: ts(),
      });
    }, 0);
  }

  // ── Attach / Detach ─────────────────────────────────────
  function attachTypingArea(el) {
    if (!el) return;

    const handlers = {
      keydown: onKeydown,
      compositionstart: onCompositionStart,
      compositionupdate: onCompositionUpdate,
      compositionend: onCompositionEnd,
      beforeinput: onBeforeInput,
      input: onInput,
      click: onClick,
    };

    el.addEventListener('keydown', handlers.keydown);
    el.addEventListener('compositionstart', handlers.compositionstart);
    el.addEventListener('compositionupdate', handlers.compositionupdate);
    el.addEventListener('compositionend', handlers.compositionend);
    el.addEventListener('beforeinput', handlers.beforeinput);
    el.addEventListener('input', handlers.input);
    el.addEventListener('click', handlers.click);
    document.addEventListener('selectionchange', onSelectionChange);

    el._composing = false;
    attachedElements.push(el);

    const cleanup = () => {
      el.removeEventListener('keydown', handlers.keydown);
      el.removeEventListener('compositionstart', handlers.compositionstart);
      el.removeEventListener('compositionupdate', handlers.compositionupdate);
      el.removeEventListener('compositionend', handlers.compositionend);
      el.removeEventListener('beforeinput', handlers.beforeinput);
      el.removeEventListener('input', handlers.input);
      el.removeEventListener('click', handlers.click);
      document.removeEventListener('selectionchange', onSelectionChange);
      lastBeforeInput = null;
      delete el._composing;
    };
    cleanupFns.push(cleanup);
  }

  function detachAll() {
    cleanupFns.forEach((fn) => fn());
    cleanupFns = [];
    attachedElements = [];
  }

  // ── Selection event recording ───────────────────────────
  function recordPreviewOption(idx, char) {
    log.push({ event: 'preview_option', idx, char, ts: ts() });
  }

  function recordChangeOption(from, to, fromChar, toChar) {
    log.push({
      event: 'change_option',
      from,
      to,
      fromChar,
      toChar,
      ts: ts(),
    });
  }

  function recordSelectOption(idx, isCorrect, char) {
    log.push({
      event: 'select_option',
      idx,
      is_correct: isCorrect,
      char,
      ts: ts(),
    });
  }

  // ── Typing text commit (manual submit) ──────────────────
  // Called when user confirms their typing
  function recordCommit(text, isCorrect, targetWord) {
    log.push({
      event: 'commit',
      text: text,
      is_correct: isCorrect,
      target_word: targetWord,
      ts: ts(),
    });
  }

  // ── Essay topic select (作文选题) ───────────────────────
  // Called when the participant picks a topic to write about
  // order: 1 = first essay, 2 = second essay
  function recordEssayTopic(topicId, title, order) {
    log.push({
      event: 'essay_topic_selected',
      topic_id: topicId,
      topic_title: title,
      order: order || 1,
      ts: ts(),
    });
  }

  // ── Modification detection (post-processing) ────────────
  // Analyzes the log to detect Type A/B/C/D/E modifications
  function detectModifications() {
    // Remove old analysis markers and summaries so detection is idempotent
    const baseLog = log.filter(
      (entry) => entry.event !== 'modification_marker' && entry.event !== 'analysis_summary'
    );
    const markers = [];
    const commits = [];
    let prevInputValue = '';

    for (let i = 0; i < baseLog.length; i++) {
      const entry = baseLog[i];

      if (entry.event === 'compositionend' && entry.data) {
        commits.push({
          text: entry.data,
          caretPos: entry.caretPos,
          ts: entry.ts,
        });
      }

      if (entry.event === 'input') {
        const oldVal = prevInputValue;
        const newVal = entry.value;
        prevInputValue = newVal;

        if (oldVal.length > newVal.length) {
          const deletedLen = oldVal.length - newVal.length;
          if (deletedLen >= 2) {
            markers.push({
              event: 'modification_marker',
              type: 'TypeD',
              description: '整词重打',
              deletedLen,
              caretPos: entry.caretPos,
              ts: entry.ts,
            });
          }
        }
      }

      if (entry.event === 'keydown' && (entry.key === 'Backspace' || entry.key === 'Delete') && entry.composing) {
        markers.push({
          event: 'modification_marker',
          type: 'TypeB',
          description: '拼音拼错',
          ts: entry.ts,
        });
      }
    }

    const posMap = {};
    commits.forEach((c) => {
      const pos = c.caretPos || 0;
      if (!posMap[pos]) posMap[pos] = [];
      posMap[pos].push({ text: c.text, ts: c.ts });
    });

    Object.entries(posMap).forEach(([pos, items]) => {
      const pi = parseInt(pos, 10);
      const uniqueTexts = [...new Set(items.map((x) => x.text))];

      if (uniqueTexts.length >= 3) {
        markers.push({
          event: 'modification_marker',
          type: 'TypeC',
          description: '反复换字',
          caretPos: pi,
          ts: items[items.length - 1].ts,
        });
      }

      if (items.length >= 2) {
        for (let j = 1; j < items.length; j++) {
          if (items[j].text !== items[j - 1].text) {
            const gap = items[j].ts - items[j - 1].ts;
            if (gap < 5000) {
              const alreadyTypeC = markers.some(
                (m) => m.type === 'TypeC' && m.caretPos === pi
              );
              if (!alreadyTypeC) {
                markers.push({
                  event: 'modification_marker',
                  type: 'TypeA',
                  description: '同音选错',
                  caretPos: pi,
                  from: items[j - 1].text,
                  to: items[j].text,
                  ts: items[j].ts,
                });
              }
            }
          }
        }
      }
    });

    let lastCaretPos = 0;
    for (let i = 0; i < baseLog.length; i++) {
      const entry = baseLog[i];
      if (entry.event === 'click' || entry.event === 'selectionchange' || entry.event === 'keydown') {
        const pos = entry.caretPos;
        if (typeof pos === 'number' && pos < lastCaretPos - 1) {
          markers.push({
            event: 'modification_marker',
            type: 'TypeE',
            description: '光标跳跃修正',
            from_pos: lastCaretPos,
            to_pos: pos,
            ts: entry.ts,
          });
        }
        if (typeof pos === 'number') lastCaretPos = pos;
      }
      if (entry.event === 'compositionend' && typeof entry.caretPos === 'number') {
        lastCaretPos = entry.caretPos + (entry.data ? entry.data.length : 0);
      }
    }

    const seen = new Set();
    const uniqueMarkers = markers.filter((m) => {
      const key = `${m.type}_${m.caretPos || m.from_pos || 'x'}_${m.ts}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });

    const selectionChangeCount = baseLog.filter((entry) => entry.event === 'change_option').length;

    const summary = uniqueMarkers.reduce(
      (acc, marker) => {
        acc.counts[marker.type] = (acc.counts[marker.type] || 0) + 1;
        acc.markers.push(marker);
        return acc;
      },
      {
        event: 'analysis_summary',
        counts: {},
        markers: [],
        selection_changes: selectionChangeCount,
      }
    );

    log = baseLog.concat(uniqueMarkers).concat(summary);
    return summary;
  }

  // ── Public API ──────────────────────────────────────────
  NS.Logger = {
    /** Start recording. Call when stimulus is shown. */
    start: () => {
      log = [];
      // Use performance.now() as clock base
      onsetTime = performance.now();
      log.push({
        event: 'stimulus_onset',
        ts: 0,
        stimulus: '',
        platform: detectPlatform(),  // 每份数据自带设备平台，分析时区分 iOS/安卓
      });
      return onsetTime;
    },

    /** Set stimulus info in the onset event */
    setStimulus: (text) => {
      if (log.length > 0 && log[0].event === 'stimulus_onset') {
        log[0].stimulus = text;
      }
    },

    /** Attach FlexKeyLogger to a typing textarea */
    attachTyping: attachTypingArea,

    /** Detach all logging from DOM elements */
    detach: detachAll,

    /** Record selection events */
    recordPreview: recordPreviewOption,
    recordChange: recordChangeOption,
    recordSelect: recordSelectOption,
    recordCommit: recordCommit,
    recordEssayTopic: recordEssayTopic,

    /** Get current timestamp (ms from onset) */
    getTs: () => ts(),

    /** Get onset base time */
    getOnset: () => onsetTime,

    /** Get the raw log */
    getLog: () => log,

    /** Get log + run modification detection */
    getFinalLog: () => {
      detectModifications();
      return [...log];
    },

    /** Clear everything */
    reset: () => {
      detachAll();
      log = [];
      onsetTime = 0;
    },
  };
})(window.CHLL);
