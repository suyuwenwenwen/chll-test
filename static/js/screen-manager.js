/* ============================================================
   screen-manager.js — Screen navigation & transitions
   Chinese Character E-Writing Diagnostic System
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  const SCREENS = ['scr-lang', 'scr-login', 'scr-welcome', 'scr-level', 'scr-quiz', 'scr-report', 'scr-account'];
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
  };
})(window.CHLL);
