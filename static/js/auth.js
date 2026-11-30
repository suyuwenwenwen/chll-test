/* ============================================================
   auth.js — 邀请码登录（无密码、无注册）
   Chinese Character E-Writing Diagnostic System

   邀请码即账号：被试只输入 8 位邀请码即可登录。
   登录态由服务端 HttpOnly Cookie 维持，前端只保存内存中的用户信息。
   ============================================================ */
window.CHLL = window.CHLL || {};

(function (NS) {
  'use strict';

  let currentUser = null;
  let currentTests = [];

  async function request(url, options) {
    const opts = Object.assign({ headers: { 'Content-Type': 'application/json' } }, options || {});
    try {
      const res = await fetch(url, opts);
      let data = null;
      try { data = await res.json(); } catch (e) { data = null; }
      return { ok: res.ok, status: res.status, data: data };
    } catch (err) {
      return { ok: false, status: 0, data: null, error: 'network' };
    }
  }

  function apply(payload) {
    if (!payload) return;
    currentUser = payload.user || null;
    currentTests = payload.tests || [];
  }

  NS.Auth = {
    user: () => currentUser,
    tests: () => currentTests,
    isLoggedIn: () => !!currentUser,

    /** 查询当前登录态（未登录返回 null，不抛错） */
    me: async () => {
      const r = await request('/api/auth/me');
      if (r.ok && r.data) {
        apply(r.data);
      } else {
        currentUser = null;
        currentTests = [];
      }
      return currentUser;
    },

    /** 用邀请码登录；extra 可带 { session_id, display_name } */
    login: async (code, extra) => {
      const body = Object.assign({ code: code }, extra || {});
      const r = await request('/api/auth/code', { method: 'POST', body: JSON.stringify(body) });
      if (r.ok && r.data) {
        apply(r.data);
        return { ok: true, linked: !!r.data.linked };
      }
      const codeName = (r.data && r.data.error) || r.error || 'network';
      return { ok: false, status: r.status, error: codeName };
    },

    /** 已登录时把当前测试会话绑定到账户 */
    link: async (sessionId) => {
      const r = await request('/api/auth/link', {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId }),
      });
      if (r.ok && r.data) {
        currentTests = r.data.tests || currentTests;
        return true;
      }
      return false;
    },

    /** 更新昵称 */
    saveName: async (name) => {
      const r = await request('/api/auth/profile', {
        method: 'POST',
        body: JSON.stringify({ display_name: name }),
      });
      if (r.ok && r.data) {
        apply(r.data);
        return true;
      }
      return false;
    },

    logout: async () => {
      await request('/api/auth/logout', { method: 'POST', body: '{}' });
      currentUser = null;
      currentTests = [];
    },
  };
})(window.CHLL);
