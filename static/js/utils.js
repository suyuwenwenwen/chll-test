/* ============================================================
   utils.js — Shared utility functions
   Chinese Character E-Writing Diagnostic System
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  // ── DOM helpers ─────────────────────────────────────────
  NS.$ = (id) => document.getElementById(id);

  NS.show = (el) => {
    if (typeof el === 'string') el = NS.$(el);
    if (el) el.style.display = '';
  };

  NS.hide = (el) => {
    if (typeof el === 'string') el = NS.$(el);
    if (el) el.style.display = 'none';
  };

  NS.addClass = (el, cls) => {
    if (typeof el === 'string') el = NS.$(el);
    if (el) el.classList.add(cls);
  };

  NS.removeClass = (el, cls) => {
    if (typeof el === 'string') el = NS.$(el);
    if (el) el.classList.remove(cls);
  };

  NS.toggleClass = (el, cls) => {
    if (typeof el === 'string') el = NS.$(el);
    if (el) el.classList.toggle(cls);
  };

  NS.hasClass = (el, cls) => {
    if (typeof el === 'string') el = NS.$(el);
    return el ? el.classList.contains(cls) : false;
  };

  // ── Fisher-Yates shuffle ────────────────────────────────
  NS.shuffle = (arr) => {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  };

  // ── Debounce ────────────────────────────────────────────
  NS.debounce = (fn, ms) => {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), ms);
    };
  };

  // ── API helpers ─────────────────────────────────────────
  NS.apiGet = async (url) => {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`GET ${url} ${res.status}`);
    return res.json();
  };

  NS.apiPost = async (url, body) => {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`POST ${url} ${res.status}`);
    return res.json();
  };

  // ── Chinese character helpers ───────────────────────────
  // Check if a string contains only Chinese characters
  NS.isChinese = (s) => /^[\u4e00-\u9fff]+$/.test(s);

  // Extract Chinese characters from a string
  NS.extractChinese = (s) => (s.match(/[\u4e00-\u9fff]/g) || []).join('');

  // Count Chinese characters
  NS.countChinese = (s) => (s.match(/[\u4e00-\u9fff]/g) || []).length;

  // ── Formatting ──────────────────────────────────────────
  NS.formatMs = (ms) => {
    if (ms < 1000) return ms + 'ms';
    return (ms / 1000).toFixed(1) + 's';
  };

  NS.formatPct = (num, total) => {
    if (total === 0) return '0%';
    return Math.round((num / total) * 100) + '%';
  };

  // ── Error handling ──────────────────────────────────────
  NS.safeStringify = (obj) => {
    try {
      return JSON.stringify(obj);
    } catch (e) {
      return '{}';
    }
  };

  NS.safeParse = (str) => {
    try {
      return JSON.parse(str);
    } catch (e) {
      return null;
    }
  };

})(window.CHLL);
