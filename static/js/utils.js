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
  // Extract Chinese characters from a string
  NS.extractChinese = (s) => (s.match(/[\u4e00-\u9fff]/g) || []).join('');

  // Count Chinese characters
  NS.countChinese = (s) => (s.match(/[\u4e00-\u9fff]/g) || []).length;

})(window.CHLL);
