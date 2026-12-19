/* E1 hero staging chrome: preview badge + old-C fallback toggle + night stars.
   No theme control is added: day/night remains strictly automatic via theme-init.js.
   No gameplay / API / voice / music logic is modified. */
(function () {
  'use strict';
  function ready(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn, { once: true });
    else fn();
  }
  ready(function () {
    var body = document.body;
    if (!body) return;
    body.classList.add('e1-home');

    // night stars overlay (only visual; CSS shows it only under html[data-theme="dark"] + body.e1-home)
    var home = document.getElementById('view-home');
    if (home && !home.querySelector('.e1-stars')) {
      var stars = document.createElement('div');
      stars.className = 'e1-stars';
      stars.setAttribute('aria-hidden', 'true');
      for (var i = 0; i < 12; i++) stars.appendChild(document.createElement('i'));
      home.insertBefore(stars, home.firstChild);
    }

    // preview chrome (hidden with ?clean=1 for screenshots / blind test)
    var clean = /(?:^|[?&])clean=1(?:&|$)/.test(window.location.search);
    if (clean) document.documentElement.classList.add('clean');
    if (!document.querySelector('.e1-chrome')) {
      var bar = document.createElement('div');
      bar.className = 'e1-chrome';
      bar.setAttribute('role', 'note');
      var label = document.createElement('b');
      label.textContent = 'E1 HERO · 预览';
      bar.appendChild(label);
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.id = 'e1-toggle-old';
      btn.textContent = '切回旧 C 版';
      btn.title = '只在本预览页切换显示：旧 C 版（当前线上首页样式）；不改变线上，也不是主题开关';
      btn.addEventListener('click', function () {
        var isE1 = body.classList.toggle('e1-home');
        btn.textContent = isE1 ? '切回旧 C 版' : '切回 E1 新版';
        label.textContent = isE1 ? 'E1 HERO · 预览' : '旧 C 版 · 回退对照';
      });
      bar.appendChild(btn);
      body.appendChild(bar);
    }

    // optional start in old-C fallback for comparison screenshots: ?legacy=1
    if (/(?:^|[?&])legacy=1(?:&|$)/.test(window.location.search)) {
      body.classList.remove('e1-home');
      var t = document.getElementById('e1-toggle-old');
      if (t) t.textContent = '切回 E1 新版';
    }
    window.__E1_PREVIEW__ = { stage: 'blender-preview/hero-v2', toggle: 'body.e1-home', clean: clean };
  });
})();
