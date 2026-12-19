/* E1 main homepage controller (live) — no preview badge.
   - normal visit: body.e1-home (E1 hero; day/night auto via theme-init)
   - ?legacy=1: old C home (body class removed) + tiny "切回 E1 新版" fallback chip
   Old C assets/CSS remain untouched; fallback can be removed from URL. */
(function () {
  'use strict';
  function ready(fn) { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn, { once: true }); else fn(); }
  ready(function () {
    var body = document.body; if (!body) return;
    var legacy = /(?:^|[?&])legacy=1(?:&|$)/.test(window.location.search);
    if (legacy) {
      body.classList.remove('e1-home');
      if (!document.getElementById('e1-legacy-chip')) {
        var chip = document.createElement('div'); chip.id = 'e1-legacy-chip'; chip.className = 'e1-chrome';
        var b = document.createElement('b'); b.textContent = '旧 C 版 · 回退对照'; chip.appendChild(b);
        var a = document.createElement('a'); a.href = window.location.pathname; a.textContent = '切回 E1 新版';
        a.style.cssText = 'border:1px solid rgba(251,246,234,.28);background:rgba(251,246,234,.1);color:#FBF6EA;padding:4px 8px;border-radius:6px;text-decoration:none;font-size:11px';
        chip.appendChild(a); body.appendChild(chip);
      }
      window.__E1_MODE__ = 'legacy';
      return;
    }
    body.classList.add('e1-home');
    window.__E1_MODE__ = 'e1';
  });
})();
