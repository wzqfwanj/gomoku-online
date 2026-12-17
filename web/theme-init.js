/* 森林主题：严格按本地现实时间自动切换（晨光日间 / 星夜夜间），不提供手动切换或覆盖。
 * 同步加载在 <head>，在首次绘制前写入 data-theme，避免闪屏；无 JS 时 CSS 默认日间。
 * 纯本地计算，无网络请求、无定位权限、无 localStorage。
 * 日出/日落按北纬约 30° 的季节性日照长度近似（以本地时钟正午为太阳正午）。
 * 页面跨过下一次日出/日落时刻自动换装；刷新、重新打开、切回标签页都会按当前时间重新判定。
 */
(function () {
  'use strict';

  var LAT_DEG = 30; // 北纬近似（中国大部分用户所在中纬度）；无需定位
  var root = document.documentElement;
  var timer = 0;
  var started = false;
  var listeners = [];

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
    return computeAuto(new Date());
  }

  function updateMeta(theme) {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', theme === 'dark' ? '#15211D' : '#F8F3E7');
  }

  function notify(theme) {
    for (var i = 0; i < listeners.length; i++) {
      try { listeners[i](theme); } catch (err) { /* 忽略单个监听错误 */ }
    }
  }

  function apply(theme, silent) {
    theme = theme === 'dark' ? 'dark' : 'light';
    root.setAttribute('data-theme', theme);
    root.setAttribute('data-theme-mode', 'auto');
    updateMeta(theme);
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
    applyAuto();
    scheduleNext();
  }

  function refresh() {
    var theme = computeAuto(new Date());
    if (root.getAttribute('data-theme') !== theme) apply(theme);
    return theme;
  }

  function start() {
    if (started) return;
    started = true;
    refresh();
    scheduleNext();
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) {
        refresh();
        scheduleNext();
      }
    });
    window.addEventListener('focus', function () {
      refresh();
      scheduleNext();
    });
    window.addEventListener('pageshow', function () {
      refresh();
      scheduleNext();
    });
  }

  function onChange(fn) {
    if (typeof fn === 'function') listeners.push(fn);
  }

  // 首屏：在样式表应用前同步写入当前本地时间对应的主题
  apply(computeAuto(new Date()), true);
  scheduleNext();

  window.FairytaleTheme = {
    LAT_DEG: LAT_DEG,
    computeAuto: computeAuto,
    getSunTimes: getSunTimes,
    nextBoundary: nextBoundary,
    current: current,
    start: start,
    refresh: refresh,
    onChange: onChange,
    applyAuto: applyAuto,
    handleBoundary: handleBoundary
  };
})();
