/* ============================================================
   screen-manager.js — Screen navigation & transitions
   Chinese Character E-Writing Diagnostic System
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  const SCREENS = ['scr-lang', 'scr-welcome', 'scr-level', 'scr-quiz', 'scr-report'];
  let currentScreen = null;

  NS.ScreenManager = {
    /** Switch to a screen by id */
    show: (screenId) => {
      SCREENS.forEach((id) => {
        const el = NS.$(id);
        if (el) el.classList.remove('active');
      });
      const target = NS.$(screenId);
      if (target) {
        target.classList.add('active');
        currentScreen = screenId;
      }
      // 供 CSS 按当前屏幕做定制（如答题页隐藏顶部标题区）
      document.body.dataset.screen = screenId;
    },

    /** Get current active screen id */
    current: () => currentScreen,

    /** Show fixation cross for duration ms, then call callback */
    fixation: (durationMs, callback, hintKey) => {
      const overlay = NS.$('fix-overlay');
      const hint = NS.$('fix-hint');
      if (hintKey) hint.textContent = NS.i18n.t(hintKey);

      overlay.classList.add('on');

      if (durationMs > 0) {
        setTimeout(() => {
          overlay.classList.remove('on');
          if (callback) callback();
        }, durationMs);
      }
    },

    /** Show fixation, hide it after callback returns */
    fixationAsync: (durationMs, hintKey) => {
      return new Promise((resolve) => {
        const overlay = NS.$('fix-overlay');
        const hint = NS.$('fix-hint');
        if (hintKey) hint.textContent = NS.i18n.t(hintKey);

        overlay.classList.add('on');
        setTimeout(() => {
          overlay.classList.remove('on');
          resolve();
        }, durationMs);
      });
    },
  };
})(window.CHLL);
