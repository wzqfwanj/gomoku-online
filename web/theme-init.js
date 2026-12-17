/* 森林主题：默认按本地时间自动切换（晨光日间 / 星夜夜间），手动点击仅作临时预览。
 * 同步加载在 <head>，在首次绘制前写入 data-theme，避免闪屏；无 JS 时 CSS 默认日间。
 * 纯本地计算，无网络请求。日出/日落按北纬约 30° 的季节性日照长度近似
 * （以本地时钟正午为太阳正午，不依赖定位权限与外部接口）。
 */
(function () {
  'use strict';

  var LAT_DEG = 30; // 北纬近似（中国大部分用户所在中纬度）；无需定位
  var root = document.documentElement;
  var manual = null; // 'light' | 'dark' | null，仅内存保存，不写 localStorage
  var timer = 0;
  var started = false;
  var listeners = [];

  function readOverrideFromUrl() {
    try {
      var value = new URLSearchParams(window.location.search).get('theme');
      if (value === 'day' || value === 'light') return 'light';
      if (value === 'night' || value === 'dark') return 'dark';
    } catch (err) {
      /* 忽略 */
    }
    return null;
  }

  function dayOfYear(date) {
    var start = new Date(date.getFullYear(), 0, 1);
    var current = new Date(date.getFullYear(), date.getMonth(), date.getDate());
    return Math.round((current - start) / 86400000) + 1;
  }

  /* 约北纬 30° 的本地日出/日落近似（返回本地时钟分钟数） */
  function getSunTimes(date) {
    var d = date instanceof Date ? date : new Date();
    var rad = Math.PI / 180;
    var n = dayOfYear(d);
    var decl = 23.44 * Math.sin(2 * Math.PI * (284 + n) / 365.24) * rad;
    var lat = LAT_DEG * rad;
    var cosH = -Math.tan(lat) * Math.tan(decl);
    if (cosH > 1) cosH = 1;
    if (cosH < -1) cosH = -1;
    var daylightHours = (2 * Math.acos(cosH) / rad) / 15;
    var sunrise = 12 - daylightHours / 2;
    var sunset = 12 + daylightHours / 2;
    return {
      sunrise: Math.round(sunrise * 60),
      sunset: Math.round(sunset * 60),
      sunriseLabel: formatMinutes(Math.round(sunrise * 60)),
      sunsetLabel: formatMinutes(Math.round(sunset * 60))
    };
  }

  function formatMinutes(total) {
    var m = ((total % 1440) + 1440) % 1440;
    var h = Math.floor(m / 60);
    var mm = m % 60;
    return (h < 10 ? '0' : '') + h + ':' + (mm < 10 ? '0' : '') + mm;
  }

  function minutesOfDay(date) {
    return date.getHours() * 60 + date.getMinutes() + date.getSeconds() / 60 + date.getMilliseconds() / 60000;
  }

  function computeAuto(date) {
    var d = date instanceof Date ? date : new Date();
    var sun = getSunTimes(d);
    var now = minutesOfDay(d);
    return now >= sun.sunrise && now < sun.sunset ? 'light' : 'dark';
  }

  function current() {
    return manual || computeAuto(new Date());
  }

  function isManual() {
    return manual !== null;
  }

  function updateMeta(theme) {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', theme === 'dark' ? '#15211D' : '#F8F3E7');
  }

  function updateToggle(theme) {
    var btn = document.getElementById('theme-toggle');
    if (!btn) return;
    var label = btn.querySelector('.theme-toggle-text');
    var next = theme === 'dark' ? '回到白天' : '入夜';
    if (label) label.textContent = next;
    var name = theme === 'dark' ? '星夜' : '晨光';
    var base = isManual() ? '正在临时预览' + name + '；刷新页面或跨过日出/日落时刻后恢复跟随本地时间'
      : '主题跟随本地时间，当前为' + name + '；点击可临时切换';
    btn.setAttribute('title', base);
    btn.setAttribute('aria-label', base);
    btn.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
    btn.setAttribute('data-theme-mode', isManual() ? 'manual' : 'auto');
  }

  function notify(theme) {
    for (var i = 0; i < listeners.length; i++) {
      try { listeners[i](theme, isManual()); } catch (err) { /* 忽略单个监听错误 */ }
    }
  }

  function apply(theme, silent) {
    theme = theme === 'dark' ? 'dark' : 'light';
    root.setAttribute('data-theme', theme);
    root.setAttribute('data-theme-mode', isManual() ? 'manual' : 'auto');
    updateMeta(theme);
    updateToggle(theme);
    if (!silent) notify(theme);
  }

  function applyAuto() {
    apply(computeAuto(new Date()));
  }

  function nextBoundary(date) {
    var d = date instanceof Date ? date : new Date();
    var sun = getSunTimes(d);
    var y = d.getFullYear();
    var m = d.getMonth();
    var day = d.getDate();
    var candidates = [
      new Date(y, m, day, 0, 0, 0, 0).getTime() + sun.sunrise * 60000,
      new Date(y, m, day, 0, 0, 0, 0).getTime() + sun.sunset * 60000,
      new Date(y, m, day + 1, 0, 0, 0, 0).getTime() + getSunTimes(new Date(y, m, day + 1)).sunrise * 60000
    ];
    var now = d.getTime();
    for (var i = 0; i < candidates.length; i++) {
      if (candidates[i] > now + 500) return candidates[i];
    }
    return candidates[candidates.length - 1];
  }

  function scheduleNext() {
    if (timer) window.clearTimeout(timer);
    var now = new Date();
    var at = nextBoundary(now);
    var delay = Math.max(1000, Math.min(at - now.getTime() + 80, 2147483000));
    timer = window.setTimeout(handleBoundary, delay);
  }

  function handleBoundary() {
    timer = 0;
    if (manual !== null) manual = null; // 跨过阈值后回到自动（临时预览结束）
    applyAuto();
    scheduleNext();
  }

  function refresh() {
    if (manual !== null) return;
    var theme = computeAuto(new Date());
    if (root.getAttribute('data-theme') !== theme || root.getAttribute('data-theme-mode') !== 'auto') apply(theme);
    else updateToggle(theme);
  }

  function setManual(theme) {
    manual = theme === 'dark' ? 'dark' : 'light';
    apply(manual);
    scheduleNext();
  }

  function clearManual() {
    manual = null;
    applyAuto();
    scheduleNext();
  }

  function toggle() {
    setManual(current() === 'dark' ? 'light' : 'dark');
  }

  function start() {
    if (started) return;
    started = true;
    updateToggle(current());
    scheduleNext();
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) {
        if (manual === null) refresh();
        scheduleNext();
      }
    });
    window.addEventListener('focus', function () {
      if (manual === null) refresh();
      scheduleNext();
    });
    window.addEventListener('pageshow', function () {
      if (manual === null) refresh();
      scheduleNext();
    });
  }

  function onChange(fn) {
    if (typeof fn === 'function') listeners.push(fn);
  }

  manual = readOverrideFromUrl();
  apply(manual || computeAuto(new Date()), true);
  scheduleNext();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { updateToggle(current()); });
  }

  window.FairytaleTheme = {
    LAT_DEG: LAT_DEG,
    computeAuto: computeAuto,
    getSunTimes: getSunTimes,
    nextBoundary: nextBoundary,
    current: current,
    isManual: isManual,
    manualTheme: function () { return manual; },
    start: start,
    refresh: refresh,
    toggle: toggle,
    setManual: setManual,
    clearManual: clearManual,
    onChange: onChange,
    applyAuto: applyAuto,
    handleBoundary: handleBoundary
  };
})();
