/*!
 * 游戏音效系统 · 童话森林 / 八音盒 / 手作木质
 * 纯 Web Audio API 实时合成：无外链、无下载、0 文件体积、离线可用。
 * 与现有背景音乐（<audio> 外链）和语音（WebRTC）完全独立；不改任何玩法逻辑。
 *
 * 唯一对外接口：window.GameSFX
 *   play(name, opts)   播放一个合成音效（同音 60ms 节流；未解锁/未开启/无 AudioContext 时静默 no-op）
 *   unlock()           首次用户手势时创建/恢复 AudioContext（由本文件全局手势监听自动调用）
 *   setEnabled(on)     开/关音效（localStorage 记忆；与音乐静音互不影响）
 *   toggle() / isEnabled()
 * 音效开关：#sfx-toggle（aria-pressed / aria-label / title 由本文件维护）。
 */
(function () {
  'use strict';

  if (window.GameSFX) return;

  var LS_KEY = 'gomoku:sfx:enabled';
  var MASTER_GAIN = 0.28;        /* 低 master gain：0.2–0.35，柔和、不盖过语音/音乐 */
  var THROTTLE_MS = 60;          /* 同音效节流 60ms */

  var st = {
    enabled: true,
    gesture: false,
    ctx: null,
    master: null,
    last: {},
    toggleBound: false
  };

  function readEnabled() {
    try {
      var raw = window.localStorage.getItem(LS_KEY);
      if (raw === '0') return false;
      if (raw === '1') return true;
    } catch (e) { /* 隐私模式/禁用 localStorage：默认开 */ }
    return true;
  }

  function writeEnabled(on) {
    try { window.localStorage.setItem(LS_KEY, on ? '1' : '0'); } catch (e) { /* 忽略 */ }
  }

  st.enabled = readEnabled();

  function getCtor() {
    var Ctor = window.AudioContext || window.webkitAudioContext;
    return typeof Ctor === 'function' ? Ctor : null;
  }

  function resumeCtx() {
    if (!st.ctx) return;
    try {
      if (st.ctx.state === 'suspended' && typeof st.ctx.resume === 'function') {
        var p = st.ctx.resume();
        if (p && typeof p.catch === 'function') p.catch(function () {});
      }
    } catch (e) { /* 恢复失败：静默 */ }
  }

  function ensureCtx() {
    if (!st.enabled) return null;
    if (!st.gesture && !st.ctx) return null; /* 首次用户手势前不创建 AudioContext */
    if (st.ctx) { resumeCtx(); return st.ctx; }
    var Ctor = getCtor();
    if (!Ctor) return null;
    try {
      var ctx = new Ctor();
      var master = ctx.createGain();
      master.gain.value = MASTER_GAIN;
      master.connect(ctx.destination);
      st.ctx = ctx;
      st.master = master;
      resumeCtx();
      return ctx;
    } catch (e) {
      st.ctx = null;
      st.master = null;
      return null;
    }
  }

  function unlock() {
    st.gesture = true;
    if (st.enabled) ensureCtx();
  }

  /* ------------------------------ 合成基元 ------------------------------ */

  function setParam(param, value, when) {
    if (!param) return;
    try {
      if (typeof param.setValueAtTime === 'function') param.setValueAtTime(value, when);
      else param.value = value;
    } catch (e) { try { param.value = value; } catch (e2) {} }
  }

  function rampParam(param, value, when, mode) {
    if (!param) return;
    try {
      var fn = param[mode];
      if (typeof fn === 'function') fn.call(param, value, when);
      else param.value = value;
    } catch (e) { try { param.value = value; } catch (e2) {} }
  }

  function tone(ctx, base, o) {
    var when = base + (o.t || 0);
    var dur = Math.max(0.03, o.dur || 0.12);
    var attack = Math.min(dur * 0.5, o.attack == null ? 0.006 : o.attack);
    var decay = o.decay == null ? Math.max(0.025, dur - attack) : o.decay;
    var vol = o.vol == null ? 0.12 : o.vol;
    var osc = ctx.createOscillator();
    var gain = ctx.createGain();
    osc.type = o.type || 'sine';
    setParam(osc.frequency, o.freq, when);
    if (o.slide) {
      rampParam(osc.frequency, Math.max(20, o.slide), when + dur, 'exponentialRampToValueAtTime');
    }
    rampParam(gain.gain, 0.0001, when, 'setValueAtTime');
    rampParam(gain.gain, vol, when + attack, 'linearRampToValueAtTime');
    rampParam(gain.gain, 0.0001, when + attack + decay, 'exponentialRampToValueAtTime');
    osc.connect(gain);
    gain.connect(st.master);
    osc.start(when);
    osc.stop(when + attack + decay + 0.04);
  }

  /* ------------------------------ 音色库 ------------------------------ */
  /* 每个音色 = 若干 sine/triangle 短音（+ADSR / 频率滑落）。时长均为 30–340ms 级别。 */

  var sounds = {};

  function mk(t, freq, type, dur, vol, extra) {
    var x = { t: t || 0, freq: freq, type: type || 'sine', dur: dur || 0.1, vol: vol == null ? 0.12 : vol };
    if (extra) {
      Object.keys(extra).forEach(function (k) { x[k] = extra[k]; });
    }
    return x;
  }

  function def(name, notes) {
    sounds[name] = notes;
  }

  /* 全局：按钮/页签/弹窗/轮到/提示/禁用错误 */
  def('ui-click', [mk(0, 660, 'triangle', 0.055, 0.11, { decay: 0.045 }), mk(0.005, 990, 'sine', 0.045, 0.04)]);
  def('ui-pop', [mk(0, 440, 'sine', 0.11, 0.10), mk(0.055, 660, 'sine', 0.14, 0.08)]);
  def('ui-close', [mk(0, 660, 'sine', 0.10, 0.08), mk(0.045, 440, 'sine', 0.12, 0.07)]);
  def('ui-turn', [mk(0, 784, 'sine', 0.22, 0.13, { attack: 0.01 }), mk(0.085, 988, 'triangle', 0.22, 0.08), mk(0.17, 1175, 'sine', 0.24, 0.065)]);
  def('ui-hint', [mk(0, 880, 'sine', 0.18, 0.11, { attack: 0.01 }), mk(0.07, 1319, 'triangle', 0.20, 0.07)]);
  def('ui-error', [mk(0, 233, 'triangle', 0.11, 0.13), mk(0.085, 185, 'triangle', 0.14, 0.10)]);
  def('ui-disabled', [mk(0, 150, 'triangle', 0.06, 0.07), mk(0.025, 110, 'sine', 0.06, 0.06)]);
  def('ui-toggle', [mk(0, 720, 'triangle', 0.05, 0.09), mk(0.03, 960, 'sine', 0.05, 0.05)]);

  /* 五子棋：木质落子（黑低/白高）、悔棋、五连、胜负平 */
  def('gomoku-stone-black', [mk(0, 196, 'triangle', 0.075, 0.34, { attack: 0.003, decay: 0.07, slide: 132 }), mk(0, 520, 'sine', 0.03, 0.11)]);
  def('gomoku-stone-white', [mk(0, 262, 'triangle', 0.075, 0.32, { attack: 0.003, decay: 0.07, slide: 174 }), mk(0, 700, 'sine', 0.03, 0.10)]);
  def('gomoku-undo', [mk(0, 330, 'triangle', 0.10, 0.14, { slide: 262 }), mk(0.085, 247, 'sine', 0.14, 0.10)]);
  def('gomoku-five', [mk(0, 1319, 'sine', 0.20, 0.11), mk(0.07, 1568, 'triangle', 0.20, 0.08), mk(0.14, 1976, 'sine', 0.22, 0.075), mk(0.21, 2637, 'sine', 0.24, 0.05)]);
  def('gomoku-win', [mk(0, 523, 'sine', 0.20, 0.13), mk(0.11, 659, 'sine', 0.20, 0.11), mk(0.22, 784, 'triangle', 0.22, 0.10), mk(0.34, 1047, 'sine', 0.32, 0.10)]);
  def('gomoku-lose', [mk(0, 392, 'sine', 0.22, 0.10), mk(0.13, 330, 'sine', 0.24, 0.09), mk(0.27, 262, 'triangle', 0.34, 0.085)]);
  def('gomoku-draw', [mk(0, 440, 'sine', 0.20, 0.09), mk(0.14, 392, 'sine', 0.24, 0.08)]);

  /* 连连看：选牌、八音盒上行两音配对、失败、提示、连击/清盘、胜负 */
  def('llk-select', [mk(0, 520, 'triangle', 0.045, 0.13, { slide: 440 }), mk(0, 880, 'sine', 0.035, 0.05)]);
  def('llk-deselect', [mk(0, 392, 'triangle', 0.045, 0.08)]);
  def('llk-match', [mk(0, 659, 'sine', 0.16, 0.13), mk(0.10, 988, 'sine', 0.22, 0.12), mk(0.10, 988, 'triangle', 0.20, 0.055)]);
  def('llk-fail', [mk(0, 220, 'triangle', 0.11, 0.10), mk(0.085, 175, 'sine', 0.14, 0.085)]);
  def('llk-hint', [mk(0, 880, 'sine', 0.16, 0.10), mk(0.08, 1319, 'sine', 0.20, 0.075)]);
  def('llk-combo', [mk(0, 988, 'sine', 0.12, 0.10), mk(0.05, 1175, 'sine', 0.12, 0.085), mk(0.10, 1568, 'sine', 0.16, 0.075)]);
  def('llk-clear', [mk(0, 659, 'sine', 0.18, 0.11), mk(0.07, 784, 'sine', 0.18, 0.10), mk(0.14, 988, 'sine', 0.20, 0.095), mk(0.21, 1319, 'sine', 0.28, 0.09)]);
  def('llk-win', [mk(0, 659, 'sine', 0.18, 0.12), mk(0.09, 784, 'sine', 0.18, 0.105), mk(0.18, 988, 'sine', 0.20, 0.10), mk(0.27, 1319, 'sine', 0.32, 0.10)]);
  def('llk-lose', [mk(0, 523, 'sine', 0.20, 0.09), mk(0.12, 440, 'sine', 0.22, 0.085), mk(0.24, 349, 'sine', 0.32, 0.08)]);

  /* 大富翁：木骰滚动+落定、移动/落格、买地、付租、过起点、建房/旅馆、监狱、破产/胜负 */
  def('mono-dice', [mk(0, 240, 'triangle', 0.06, 0.18, { slide: 200 }), mk(0.09, 300, 'triangle', 0.055, 0.15, { slide: 240 }), mk(0.18, 210, 'triangle', 0.06, 0.16, { slide: 170 }), mk(0.28, 330, 'triangle', 0.05, 0.13, { slide: 260 }), mk(0.44, 150, 'triangle', 0.09, 0.24, { slide: 105 }), mk(0.44, 420, 'sine', 0.04, 0.08)]);
  def('mono-move', [mk(0, 196, 'triangle', 0.07, 0.14, { slide: 160 }), mk(0.10, 220, 'triangle', 0.07, 0.11, { slide: 180 })]);
  def('mono-land', [mk(0, 180, 'triangle', 0.08, 0.14, { slide: 120 }), mk(0, 480, 'sine', 0.03, 0.06)]);
  def('mono-buy', [mk(0, 523, 'sine', 0.14, 0.11), mk(0.08, 659, 'sine', 0.16, 0.11), mk(0.16, 988, 'sine', 0.24, 0.09), mk(0.16, 1319, 'triangle', 0.20, 0.05)]);
  def('mono-rent', [mk(0, 330, 'triangle', 0.09, 0.11, { slide: 262 }), mk(0.10, 247, 'triangle', 0.12, 0.10, { slide: 196 })]);
  def('mono-pass-go', [mk(0, 784, 'sine', 0.15, 0.10), mk(0.07, 988, 'sine', 0.16, 0.10), mk(0.14, 1319, 'sine', 0.24, 0.10)]);
  def('mono-build', [mk(0, 140, 'triangle', 0.075, 0.24, { slide: 100 }), mk(0, 560, 'sine', 0.03, 0.08), mk(0.10, 523, 'sine', 0.16, 0.09), mk(0.19, 659, 'sine', 0.18, 0.08)]);
  def('mono-hotel', [mk(0, 140, 'triangle', 0.075, 0.24, { slide: 100 }), mk(0.08, 659, 'sine', 0.15, 0.10), mk(0.15, 784, 'sine', 0.15, 0.095), mk(0.22, 988, 'sine', 0.18, 0.09), mk(0.29, 1319, 'sine', 0.26, 0.08)]);
  def('mono-jail', [mk(0, 220, 'triangle', 0.13, 0.12, { slide: 165 }), mk(0.14, 175, 'sine', 0.18, 0.10, { slide: 130 })]);
  def('mono-release', [mk(0, 392, 'sine', 0.12, 0.10), mk(0.09, 523, 'sine', 0.14, 0.10), mk(0.18, 784, 'sine', 0.22, 0.09)]);
  def('mono-bankrupt', [mk(0, 330, 'triangle', 0.16, 0.10, { slide: 262 }), mk(0.14, 262, 'triangle', 0.18, 0.09, { slide: 196 }), mk(0.30, 196, 'sine', 0.32, 0.085)]);
  def('mono-win', [mk(0, 523, 'sine', 0.18, 0.12), mk(0.09, 659, 'sine', 0.18, 0.11), mk(0.18, 784, 'sine', 0.20, 0.105), mk(0.27, 1047, 'sine', 0.34, 0.11)]);
  def('mono-lose', [mk(0, 440, 'sine', 0.20, 0.09), mk(0.12, 349, 'sine', 0.22, 0.085), mk(0.24, 262, 'sine', 0.32, 0.08)]);
  def('mono-pass', [mk(0, 360, 'triangle', 0.06, 0.09), mk(0.055, 300, 'triangle', 0.08, 0.07)]);

  /* ------------------------------ 播放 API ------------------------------ */

  function play(name, opts) {
    opts = opts || {};
    if (!name || !sounds[name]) return false;
    if (!st.enabled && !opts.force) return false;
    if (!st.gesture && !st.ctx) return false;
    var now = (window.performance && typeof window.performance.now === 'function') ? window.performance.now() : Date.now();
    if (!opts.force && st.last[name] && now - st.last[name] < THROTTLE_MS) return false;
    var ctx = ensureCtx();
    if (!ctx || !st.master) return false;
    st.last[name] = now;
    var when = (ctx.currentTime || 0) + (opts.delay || 0);
    var notes = sounds[name];
    try {
      for (var i = 0; i < notes.length; i++) {
        var note = notes[i];
        tone(ctx, when, {
          t: note.t,
          freq: note.freq,
          type: note.type,
          dur: note.dur,
          vol: note.vol,
          attack: note.attack,
          decay: note.decay,
          slide: note.slide
        });
      }
      return true;
    } catch (e) {
      return false;
    }
  }

  function setEnabled(on) {
    on = !!on;
    var changed = on !== st.enabled;
    if (on) {
      st.enabled = true;
      writeEnabled(true);
      updateToggle();
      ensureCtx();
      if (changed) play('ui-toggle');
    } else {
      if (changed && st.enabled && st.ctx) play('ui-toggle');
      st.enabled = false;
      writeEnabled(false);
      updateToggle();
    }
    return st.enabled;
  }

  function toggle() {
    return setEnabled(!st.enabled);
  }

  function isEnabled() {
    return !!st.enabled;
  }

  /* ------------------------------ 开关 UI ------------------------------ */

  function updateToggle() {
    var btn = document.getElementById('sfx-toggle');
    if (!btn) return;
    btn.setAttribute('aria-pressed', st.enabled ? 'true' : 'false');
    btn.setAttribute('aria-label', st.enabled ? '关闭音效' : '开启音效');
    btn.title = st.enabled ? '音效：开（点击关闭）' : '音效：关（点击开启）';
    btn.classList.toggle('is-on', st.enabled);
  }

  function bindToggle() {
    updateToggle();
    var btn = document.getElementById('sfx-toggle');
    if (!btn || btn._sfxBound) return;
    btn._sfxBound = true;
    btn.addEventListener('click', function (ev) {
      if (ev) { ev.preventDefault(); ev.stopPropagation(); }
      st.gesture = true;
      toggle();
    });
  }

  /* ------------------------------ 全局手势/按钮/禁用 ------------------------------ */

  function closest(node, selector) {
    if (!node || typeof node.closest !== 'function') return null;
    try { return node.closest(selector); } catch (e) { return null; }
  }

  function onPointerDown(ev) {
    st.gesture = true;
    if (st.enabled) ensureCtx();
    var target = ev && ev.target;
    if (closest(target, '#sfx-toggle')) return;
    /* 禁用按钮：pointerdown 仍会派发；柔和“不可用”提示音 */
    if (closest(target, 'button:disabled, [aria-disabled="true"]')) play('ui-disabled');
  }

  function onFirstKey(ev) {
    if (ev && (ev.metaKey || ev.ctrlKey || ev.altKey)) return;
    unlock();
  }

  function onGlobalClick(ev) {
    var target = ev && ev.target;
    if (!target) return;
    if (closest(target, '#sfx-toggle')) return;
    var excluded = closest(target, '#music-bar, #voice-root, .voice-widget, .llk-board, .mono-board, #board, .llk-tile, .mono-tile, [data-sfx-skip]');
    if (excluded) return;
    var el = closest(target, 'button, a.fh-card, .fh-card, [role="tab"], .fh-btn');
    if (!el) return;
    if (el.disabled || el.getAttribute('aria-disabled') === 'true') return;
    play('ui-click');
  }

  function bindGlobal() {
    if (st.gestureBound) return;
    st.gestureBound = true;
    document.addEventListener('pointerdown', onPointerDown, true);
    document.addEventListener('keydown', onFirstKey, true);
    /* 首次 click 也作为手势（部分辅助技术/键盘触发只产生 click） */
    document.addEventListener('click', function () { if (!st.gesture) unlock(); }, true);
    /* 捕获阶段：早于业务按钮 handler 把自身置为 disabled/切视图，保证 ui-click 仍能柔和响一次 */
    document.addEventListener('click', onGlobalClick, true);
  }

  function init() {
    bindToggle();
    bindGlobal();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  window.GameSFX = {
    play: play,
    unlock: unlock,
    setEnabled: setEnabled,
    toggle: toggle,
    isEnabled: isEnabled,
    names: Object.keys(sounds)
  };
})();
