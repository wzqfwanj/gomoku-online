/* ============================================================================
 * 语音聊天模块（WebRTC）· web/voice.js
 * ----------------------------------------------------------------------------
 * 平台侧（app.js，由 web2 接线）约定：
 *   window.VOICE = {
 *     init(bridge),            // 一次：bridge={getRoom,getToken,getColor,apiPost,toast}
 *     updateRoom(state, color),// 每次 SSE state 到达：color 1黑 2白 0观战
 *     onSignal(payload),       // SSE event:rtc 转发：{from:1|2, data:{type,...}}
 *     stop(),                  // 离开房间：关闭连接、释放麦克风、清空并隐藏 UI
 *     getState()               // {active,connected,muted,remoteMuted,connectionState,error,...}
 *   };
 *
 * DOM 全部创建在 document.getElementById('voice-root') 内；
 * 容器定位/层级由平台 style.css 负责，本模块只建内部 .voice-widget。
 *
 * 后端接口（Lead 提供）：
 *   GET  ./api/ice  -> {iceServers:[...],ttl}
 *   POST ./api/rtc  {roomId, token, data}  data.type ∈ offer/answer/ice/voice/bye
 *   SSE  event: rtc data {"from":1|2,"data":{...}}
 *
 * 信令 data 结构（本模块两端一致，后端透传）：
 *   {type:'offer'|'answer', sdp:'...'}
 *   {type:'ice', candidate:{...}}
 *   {type:'voice', active:true|false, muted:true|false}
 *   {type:'bye'}
 *
 * 发起方规则：黑方（color=1）为 offerer；双方都 active 后黑方 createOffer，
 * 白方收到 offer 后 answer。ICE trickle 双向，远端描述设置前缓存 candidate。
 *
 * 无外域资源、无内联样式（CSP 兼容）、纯原生 JS（无构建）。
 * ========================================================================== */
(function () {
  'use strict';

  if (window.VOICE && window.VOICE.__voiceModule) return;

  /* ------------------------------------------------------------------ */
  /* 常量                                                               */
  /* ------------------------------------------------------------------ */

  var ICE_TIMEOUT = 5000;        // GET ./api/ice 超时（失败回退 STUN）
  var ICE_FALLBACK = [{ urls: 'stun:stun.miwifi.com:3478' }];
  var MAX_RETRIES = 2;           // 连接失败自动重试次数上限
  var RETRY_DELAY = 2000;        // 重试间隔
  var CONNECT_TIMEOUT = 9000;    // 发起/应答后等待 connected 的超时
  var DISCONNECT_GRACE = 3000;   // disconnected 状态观察期
  var MOUNT_RETRY_DELAY = 150;   // #voice-root 尚未就绪时的挂载重试间隔
  var MOUNT_RETRY_LIMIT = 40;
  var SPEAK_THRESHOLD = 0.045;   // 说话检测阈值（时域 RMS）
  var SPEAK_HOLD = 300;          // 指示灯保持时间
  var MIC_LABELS = {
    mic_denied: '麦克风权限被拒绝',
    mic_unavailable: '未检测到麦克风',
    mic_busy: '麦克风被占用',
    mic_insecure: '当前环境无法使用麦克风',
    mic_failed: '麦克风启动失败',
    connect_failed: '语音连接失败'
  };

  /* ------------------------------------------------------------------ */
  /* 模块状态                                                           */
  /* ------------------------------------------------------------------ */

  var bridge = null;
  var rootEl = null;
  var mounted = false;
  var ui = {};
  var st = createState();

  var pc = null;
  var localStream = null;
  var remoteStream = null;
  var audioCtx = null;
  var iceServers = null;
  var pendingCandidates = [];
  var negotiation = { offering: false, answering: false };
  var timers = { retry: 0, disconnect: 0, offer: 0, nudge: 0 };
  var mountTimer = 0;
  var mountAttempts = 0;
  var joinToken = 0;
  var selfColor = 0;
  var roomId = '';
  var meterRaf = 0;
  var meters = { local: null, remote: null };
  var audioUnlockArmed = false;
  var audioUnlockHandler = null;
  var lastNotifyAt = {};
  var signalCache = { room: '', token: '' };

  function createState() {
    return {
      visible: false,
      active: false,
      joining: false,
      connected: false,
      muted: false,
      remoteActive: false,
      remoteMuted: false,
      peerLeft: false,
      peerOffline: false,
      peerConnected: true,
      connectionState: 'new',
      iceConnectionState: 'new',
      error: '',
      retries: 0,
      reconnecting: false,
      localSpeaking: false,
      remoteSpeaking: false,
      iceTypes: []
    };
  }

  function resetState() {
    st = createState();
  }

  /* ------------------------------------------------------------------ */
  /* 小工具                                                             */
  /* ------------------------------------------------------------------ */

  function el(tag, cls) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    return node;
  }

  function noop() {}

  function clearTimer(name) {
    if (timers[name]) {
      clearTimeout(timers[name]);
      timers[name] = 0;
    }
  }

  function clearTimers() {
    clearTimer('retry');
    clearTimer('disconnect');
    clearTimer('offer');
    clearTimer('nudge');
  }

  function readBridge(name) {
    if (!bridge || typeof bridge[name] !== 'function') return '';
    try {
      var value = bridge[name]();
      return value == null ? '' : String(value);
    } catch (err) {
      return '';
    }
  }

  function normalizeColor(value) {
    var color = typeof value === 'number' ? value : Number(value);
    return color === 1 || color === 2 ? color : 0;
  }

  function notify(message, kind) {
    if (!bridge || typeof bridge.toast !== 'function' || !message) return;
    try {
      bridge.toast(message, kind || 'info');
    } catch (err) {
      /* toast 失败不影响语音 */
    }
  }

  function notifyThrottled(key, message, kind, gap) {
    var now = Date.now();
    var last = lastNotifyAt[key] || 0;
    if (now - last < (gap || 8000)) return;
    lastNotifyAt[key] = now;
    notify(message, kind);
  }

  function stopStream(stream) {
    if (!stream || typeof stream.getTracks !== 'function') return;
    try {
      stream.getTracks().forEach(function (track) {
        try {
          track.stop();
        } catch (err) {
          /* 忽略 */
        }
      });
    } catch (err) {
      /* 忽略 */
    }
  }

  /* ------------------------------------------------------------------ */
  /* 图标 / DOM                                                         */
  /* ------------------------------------------------------------------ */

  var SVG_NS = 'http://www.w3.org/2000/svg';

  function svgIcon(kind) {
    var svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    svg.setAttribute('class', 'voice-ico voice-ico--' + kind);

    function addPath(d, options) {
      var path = document.createElementNS(SVG_NS, 'path');
      path.setAttribute('d', d);
      if (options && options.fill) path.setAttribute('fill', 'currentColor');
      else path.setAttribute('fill', 'none');
      if (!(options && options.fill)) {
        path.setAttribute('stroke', 'currentColor');
        path.setAttribute('stroke-width', options && options.width ? options.width : '1.7');
        path.setAttribute('stroke-linecap', 'round');
        path.setAttribute('stroke-linejoin', 'round');
      }
      svg.appendChild(path);
    }

    if (kind === 'join') {
      // 麦克风
      addPath('M12 3.4a2.9 2.9 0 0 1 2.9 2.9v5.1a2.9 2.9 0 0 1-5.8 0V6.3A2.9 2.9 0 0 1 12 3.4Z');
      addPath('M6.6 11.1v.5a5.4 5.4 0 0 0 10.8 0v-.5');
      addPath('M12 17.1v3.2M8.9 20.4h6.2');
    } else if (kind === 'leave') {
      // 挂断
      addPath('M4.3 14.2c4-5.2 11.4-5.2 15.4 0l-2.4 2.5c-1-.3-1.9-.7-2.4-1.6-.3-.6-.2-1.3.1-1.8a12.6 12.6 0 0 0-6 0c.3.5.4 1.2.1 1.8-.5.9-1.4 1.3-2.4 1.6Z');
      addPath('M12 5.2v5.3', { width: '1.8' });
    } else if (kind === 'mic') {
      addPath('M12 3.4a2.9 2.9 0 0 1 2.9 2.9v5.1a2.9 2.9 0 0 1-5.8 0V6.3A2.9 2.9 0 0 1 12 3.4Z');
      addPath('M6.6 11.1v.5a5.4 5.4 0 0 0 10.8 0v-.5');
      addPath('M12 17.1v3.2M8.9 20.4h6.2');
    } else if (kind === 'mic-off') {
      addPath('M9 6.3a2.9 2.9 0 0 1 5.9 0v4', { width: '1.7' });
      addPath('M9 9.6v1.8a2.9 2.9 0 0 0 4.6 2.4');
      addPath('M6.6 11.1v.5a5.4 5.4 0 0 0 8.2 4.6');
      addPath('M18.8 14.6a5.4 5.4 0 0 0 .6-2.4v-.6');
      addPath('M12 17.1v3.2M8.9 20.4h6.2M4.3 4.3l15.4 15.4', { width: '1.6' });
    }
    return svg;
  }

  function getRoot() {
    var root = document.getElementById('voice-root');
    if (root) return root;
    return null;
  }

  function ensureMounted() {
    if (mounted && rootEl && rootEl.isConnected !== false && ui.widget) return true;
    var root = getRoot();
    if (!root) {
      scheduleMountRetry();
      return false;
    }
    rootEl = root;
    if (ui.widget && root.contains(ui.widget)) {
      mounted = true;
      return true;
    }
    mountAttempts = 0;
    buildDom(root);
    mounted = true;
    return true;
  }

  function scheduleMountRetry() {
    if (mountTimer || mountAttempts >= MOUNT_RETRY_LIMIT) return;
    mountAttempts += 1;
    mountTimer = setTimeout(function () {
      mountTimer = 0;
      if (!st.visible) return;
      if (ensureMounted()) render();
      else scheduleMountRetry();
    }, MOUNT_RETRY_DELAY);
  }

  function buildDom(root) {
    try {
      root.textContent = '';
    } catch (err) {
      /* 忽略 */
    }

    var widget = el('div', 'voice-widget');
    widget.id = 'voice-widget';
    widget.setAttribute('data-state', 'idle');
    widget.setAttribute('role', 'group');
    widget.setAttribute('aria-label', '语音聊天');

    // 加入 / 退出语音
    var toggle = el('button', 'voice-btn voice-btn--main');
    toggle.id = 'voice-toggle';
    toggle.type = 'button';
    toggle.setAttribute('aria-label', '加入语音通话');
    toggle.appendChild(svgIcon('join'));
    toggle.appendChild(svgIcon('leave'));
    var toggleLabel = el('span', 'voice-toggle-text');
    toggleLabel.id = 'voice-toggle-label';
    toggleLabel.textContent = '加入语音';
    toggle.appendChild(toggleLabel);
    widget.appendChild(toggle);

    // 状态文案
    var info = el('span', 'voice-info');
    var status = el('span', 'voice-status');
    status.id = 'voice-status';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    status.textContent = '语音聊天';
    var hint = el('span', 'voice-hint');
    hint.id = 'voice-hint';
    hint.textContent = '与对手实时语音通话';
    info.appendChild(status);
    info.appendChild(hint);
    widget.appendChild(info);

    // 本地 / 远端说话指示灯
    var meterBox = el('span', 'voice-meters');
    meterBox.setAttribute('aria-hidden', 'true');
    var localDot = el('i', 'voice-dot voice-dot--local');
    localDot.id = 'voice-local-indicator';
    var remoteDot = el('i', 'voice-dot voice-dot--remote');
    remoteDot.id = 'voice-remote-indicator';
    meterBox.appendChild(localDot);
    meterBox.appendChild(remoteDot);
    widget.appendChild(meterBox);

    // 静音
    var mute = el('button', 'voice-btn voice-btn--mute');
    mute.id = 'voice-mute';
    mute.type = 'button';
    mute.hidden = true;
    mute.setAttribute('aria-label', '静音');
    mute.setAttribute('aria-pressed', 'false');
    mute.title = '静音';
    mute.appendChild(svgIcon('mic'));
    mute.appendChild(svgIcon('mic-off'));
    widget.appendChild(mute);

    // 远端音频（隐藏的 audio）
    var audio = el('audio', 'voice-remote-audio');
    audio.id = 'voice-remote-audio';
    audio.autoplay = true;
    audio.setAttribute('playsinline', '');
    audio.setAttribute('aria-hidden', 'true');
    widget.appendChild(audio);

    try {
      root.appendChild(widget);
    } catch (err) {
      return;
    }

    ui = {
      widget: widget,
      toggle: toggle,
      toggleLabel: toggleLabel,
      status: status,
      hint: hint,
      localDot: localDot,
      remoteDot: remoteDot,
      mute: mute,
      audio: audio
    };

    toggle.addEventListener('click', onToggleClick);
    mute.addEventListener('click', onMuteClick);
    render();
  }

  function removeDom() {
    removeAudioUnlock();
    stopMeterLoop();
    try {
      if (rootEl && ui.widget && ui.widget.parentNode === rootEl) rootEl.removeChild(ui.widget);
    } catch (err) {
      /* 忽略 */
    }
    ui = {};
    mounted = false;
    rootEl = null;
  }

  function computePhase() {
    if (st.joining) return 'joining';
    if (st.error === 'connect_failed' || (st.error && st.error.indexOf('mic_') === 0)) return 'error';
    if (!st.active) return st.remoteActive ? 'invited' : 'idle';
    if (st.reconnecting) return 'reconnecting';
    if (st.connected) return 'connected';
    if (st.remoteActive) return 'connecting';
    return 'waiting';
  }

  function statusText() {
    if (st.joining) return '正在开启麦克风…';
    if (st.error) return MIC_LABELS[st.error] || '语音不可用';
    if (!st.active) {
      if (st.remoteActive) return '对方正在等你加入语音';
      if (!st.peerConnected) return '等待对手加入';
      return '语音聊天';
    }
    if (st.reconnecting) return '断线重连中…';
    if (st.connected) return '语音已连接';
    if (st.remoteActive) {
      if (st.peerOffline) return '对方网络未就绪，正在重试…';
      return '正在连接语音…';
    }
    if (!st.peerConnected) return '对手断线，语音保持';
    return '等待对方加入语音…';
  }

  function hintText() {
    if (!st.active) {
      if (st.error) return '点击按钮可重试';
      if (st.remoteActive) return '对方已在语音中';
      return '与对手实时语音通话';
    }
    if (st.connected) {
      var parts = [];
      if (st.muted) parts.push('你已静音');
      if (st.remoteMuted) parts.push('对方已静音');
      if (parts.length) return parts.join(' · ');
      return '语音通话中';
    }
    if (st.reconnecting) {
      return st.retries ? '自动重连 ' + st.retries + '/' + MAX_RETRIES : '正在自动重连';
    }
    if (st.remoteActive) return '正在建立连接';
    if (st.peerLeft) return '对方已退出语音，等待重新加入';
    if (!st.peerConnected) return '对手已断线，等待重连';
    return '对方加入后自动接通';
  }

  function render() {
    if (!ui.widget) return;
    try {
      var phase = computePhase();
      ui.widget.setAttribute('data-state', phase);
      ui.widget.classList.toggle('is-active', !!st.active);
      ui.widget.classList.toggle('is-connected', !!st.connected);
      ui.widget.classList.toggle('is-muted', !!st.muted);
      ui.widget.classList.toggle('is-remote-muted', !!st.remoteMuted);
      ui.widget.classList.toggle('is-peer-idle', !st.remoteActive);

      ui.toggle.disabled = !!st.joining;
      ui.toggle.setAttribute('aria-pressed', st.active ? 'true' : 'false');
      ui.toggle.setAttribute('aria-label', st.active ? '退出语音通话' : '加入语音通话');
      ui.toggleLabel.textContent = st.joining ? '连接中…' : st.active ? '退出语音' : '加入语音';

      ui.mute.hidden = !st.active;
      ui.mute.disabled = !st.active || !!st.joining;
      ui.mute.setAttribute('aria-pressed', st.muted ? 'true' : 'false');
      ui.mute.setAttribute('aria-label', st.muted ? '取消静音' : '静音');
      ui.mute.title = st.muted ? '取消静音' : '静音';

      ui.status.textContent = statusText();
      ui.hint.textContent = hintText();

      ui.localDot.classList.toggle('is-on', !!(st.active && st.localSpeaking && !st.muted));
      ui.localDot.classList.toggle('is-muted', !!(st.muted && st.active));
      ui.remoteDot.classList.toggle('is-on', !!(st.active && st.remoteSpeaking && !st.remoteMuted));
      ui.remoteDot.classList.toggle('is-idle', !st.remoteActive);
      ui.remoteDot.classList.toggle('is-muted', !!(st.remoteMuted && st.remoteActive));
    } catch (err) {
      /* 渲染失败不影响游戏 */
    }
  }

  /* ------------------------------------------------------------------ */
  /* 公开 API                                                           */
  /* ------------------------------------------------------------------ */

  function init(bridgeObj) {
    if (!bridgeObj || typeof bridgeObj !== 'object') return;
    bridge = bridgeObj;
    if (st.visible) {
      ensureMounted();
      render();
    }
  }

  function updateRoom(roomState, color) {
    try {
      if (!bridge) return;
      var nextColor = normalizeColor(color);
      var nextRoom = '';
      if (roomState && typeof roomState.room === 'string') nextRoom = roomState.room;
      if (!nextRoom) nextRoom = readBridge('getRoom');
      if (nextRoom) nextRoom = String(nextRoom);

      // 换房间：彻底重置（旧房间的连接/麦克风先释放）
      if (roomId && nextRoom && nextRoom !== roomId) hardReset();
      if (!nextRoom) nextRoom = roomId;

      var isPlayer = nextColor === 1 || nextColor === 2;
      var wasVisible = st.visible;
      var wasPeerConnected = st.peerConnected;

      if (isPlayer && selfColor && selfColor !== nextColor && st.active) {
        // 座位颜色变化（重连极端情况）：先退出旧连接，避免发起方角色错乱
        leaveVoice(false);
        selfColor = nextColor;
      }
      if (isPlayer) selfColor = nextColor;

      st.visible = !!(isPlayer && roomState && nextRoom);
      if (!st.visible) {
        if (st.active || st.joining) leaveVoice(false);
        removeDom();
        st.visible = false;
        return;
      }

      roomId = nextRoom;
      var wasPeerOffline = st.peerOffline;
      st.peerConnected = peerSeatConnected(roomState);
      if (!st.peerConnected) st.peerOffline = true;
      if (!wasVisible) st.error = '';
      if (!ensureMounted()) return;

      // 对手断线后恢复在线：黑方补发 offer 重连语音（不打断已建立的连接）
      if (
        st.active &&
        !wasPeerConnected &&
        st.peerConnected &&
        st.remoteActive &&
        !st.connected &&
        !st.reconnecting &&
        !st.joining
      ) {
        st.peerOffline = false;
        scheduleReoffer(600);
      } else if (st.peerConnected && wasPeerOffline && !st.connected) {
        st.peerOffline = false;
      }

      render();
    } catch (err) {
      /* 语音异常绝不拖垮游戏 */
    }
  }

  function onSignal(payload) {
    try {
      if (!bridge || !payload || typeof payload !== 'object') return;
      var data = payload.data;
      if (!data || typeof data !== 'object' || typeof data.type !== 'string') return;
      if (payload.from === selfColor) return; // 忽略自己发出的回声
      if (!st.visible) return;

      var type = data.type;
      if (type === 'voice') {
        handleRemoteVoice(data);
        return;
      }
      if (type === 'bye') {
        handleRemoteVoice({ active: false });
        return;
      }
      if (!st.active) return; // 未加入语音时只需知道对方是否在语音
      if (type === 'offer') handleOffer(data);
      else if (type === 'answer') handleAnswer(data);
      else if (type === 'ice') handleRemoteIce(data);
    } catch (err) {
      /* 信令异常不影响游戏 */
    }
  }

  function stop() {
    try {
      if (st.active) sendSignal({ type: 'bye' }, { quiet: true });
    } catch (err) {
      /* 忽略 */
    }
    hardReset();
  }

  function getState() {
    return {
      active: !!st.active,
      connected: !!st.connected,
      muted: !!st.muted,
      remoteMuted: !!st.remoteMuted,
      remoteActive: !!st.remoteActive,
      connectionState: st.connectionState || 'new',
      iceConnectionState: st.iceConnectionState || 'new',
      error: st.error || '',
      visible: !!st.visible,
      joining: !!st.joining,
      reconnecting: !!st.reconnecting,
      retries: st.retries,
      peerOffline: !!st.peerOffline,
      localCandidateTypes: st.iceTypes.slice()
    };
  }

  /* ------------------------------------------------------------------ */
  /* 按钮事件                                                           */
  /* ------------------------------------------------------------------ */

  function onToggleClick() {
    if (st.joining) return;
    if (st.active) leaveVoice(true);
    else joinVoice();
  }

  function onMuteClick() {
    if (!st.active) return;
    setMuted(!st.muted, true);
  }

  function setMuted(value, announce) {
    st.muted = !!value;
    if (localStream && typeof localStream.getAudioTracks === 'function') {
      localStream.getAudioTracks().forEach(function (track) {
        try {
          track.enabled = !st.muted;
        } catch (err) {
          /* 忽略 */
        }
      });
    }
    if (st.muted) setSpeaking('local', false);
    render();
    if (st.active) sendVoiceState({ quiet: true });
    if (announce) notify(st.muted ? '已静音' : '已取消静音', 'info');
  }

  /* ------------------------------------------------------------------ */
  /* 加入 / 退出语音                                                     */
  /* ------------------------------------------------------------------ */

  function joinVoice() {
    if (!st.visible || !bridge || st.joining || st.active) return;
    var token = ++joinToken;
    st.error = '';
    st.retries = 0;
    st.reconnecting = false;
    st.peerOffline = false;
    st.peerLeft = false;
    st.joining = true;
    st.connectionState = 'new';
    st.iceConnectionState = 'new';
    st.iceTypes = [];
    render();

    requestMic().then(function (stream) {
      if (token !== joinToken || !st.joining) {
        stopStream(stream);
        return null;
      }
      localStream = stream;
      ensureAudioContext();
      meters.local = setupMeter(stream);
      startMeterLoop();
      ensureLocalTracks();
      return fetchIceServers();
    }).then(function (servers) {
      if (token !== joinToken || !st.joining) return;
      iceServers = servers && servers.length ? servers : ICE_FALLBACK.slice();
      st.joining = false;
      st.active = true;
      st.muted = false;
      st.error = '';
      // 确保本地轨道是启用状态
      if (localStream && typeof localStream.getAudioTracks === 'function') {
        localStream.getAudioTracks().forEach(function (track) {
          try {
            track.enabled = true;
          } catch (err) {
            /* 忽略 */
          }
        });
      }
      render();
      sendVoiceState({ quiet: true });
      if (st.remoteActive) {
        armConnectWatchdog(CONNECT_TIMEOUT);
        if (selfColor === 1) startOffer();
      }
    }).catch(function (err) {
      if (token !== joinToken) return;
      st.joining = false;
      st.active = false;
      handleMicFailure(err);
    });
  }

  function leaveVoice(sendBye) {
    if (sendBye && st.active) sendSignal({ type: 'bye' }, { quiet: true });
    joinToken += 1;
    clearTimers();
    negotiation.offering = false;
    negotiation.answering = false;
    teardownPeer();
    stopMeters();
    stopLocalStream();
    closeAudioContext();

    st.joining = false;
    st.active = false;
    st.muted = false;
    st.remoteMuted = false;
    st.connected = false;
    st.reconnecting = false;
    st.retries = 0;
    st.error = '';
    st.peerOffline = false;
    st.connectionState = 'closed';
    st.iceConnectionState = 'closed';
    st.localSpeaking = false;
    st.remoteSpeaking = false;
    if (ui.localDot) ui.localDot.classList.remove('is-on');
    if (ui.remoteDot) ui.remoteDot.classList.remove('is-on');
    render();
  }

  function requestMic() {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      var unsupported = new Error('media_devices_unavailable');
      unsupported.name = 'SecurityError';
      return Promise.reject(unsupported);
    }
    var constraints = {
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true
      },
      video: false
    };
    var result;
    try {
      result = navigator.mediaDevices.getUserMedia(constraints);
    } catch (err) {
      return Promise.reject(err);
    }
    if (!result || typeof result.then !== 'function') {
      return Promise.reject(new Error('getUserMedia_unsupported'));
    }
    return result.then(function (stream) {
      if (!stream || typeof stream.getAudioTracks !== 'function' || stream.getAudioTracks().length === 0) {
        stopStream(stream);
        var empty = new Error('no_audio_track');
        empty.name = 'NotFoundError';
        throw empty;
      }
      return stream;
    });
  }

  function handleMicFailure(err) {
    var key = 'mic_failed';
    var message = '无法启动麦克风，请稍后重试';
    var name = err && (err.name || err.code) ? String(err.name || err.code) : '';
    if (name === 'SecurityError' || window.isSecureContext === false) {
      key = 'mic_insecure';
      message = '当前环境无法使用麦克风（需要 HTTPS 或 localhost）';
    } else if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
      key = 'mic_denied';
      message = '麦克风权限被拒绝，请在浏览器网站设置中允许麦克风后重试';
    } else if (name === 'NotFoundError' || name === 'DevicesNotFoundError' || name === 'OverconstrainedError') {
      key = 'mic_unavailable';
      message = '未检测到可用的麦克风设备';
    } else if (name === 'NotReadableError' || name === 'TrackStartError' || name === 'AbortError') {
      key = 'mic_busy';
      message = '麦克风被其他程序占用，无法启动';
    }
    st.error = key;
    st.connectionState = 'closed';
    st.iceConnectionState = 'closed';
    teardownPeer();
    stopMeters();
    stopLocalStream();
    closeAudioContext();
    render();
    notify(message, 'error');
  }

  /* ------------------------------------------------------------------ */
  /* ICE 配置                                                           */
  /* ------------------------------------------------------------------ */

  function fetchIceServers() {
    return new Promise(function (resolve) {
      var settled = false;
      var timer = 0;
      var controller = null;
      var abortTimer = 0;

      function finish(list) {
        if (settled) return;
        settled = true;
        if (timer) clearTimeout(timer);
        if (abortTimer) clearTimeout(abortTimer);
        var normalized = normalizeIceServers(list);
        resolve(normalized.length ? normalized : ICE_FALLBACK.slice());
      }

      timer = setTimeout(function () {
        try {
          if (controller) controller.abort();
        } catch (err) {
          /* 忽略 */
        }
        finish(ICE_FALLBACK);
      }, ICE_TIMEOUT);

      var options = {
        method: 'GET',
        headers: { Accept: 'application/json' },
        cache: 'no-store'
      };
      if (typeof AbortController !== 'undefined') {
        controller = new AbortController();
        options.signal = controller.signal;
        abortTimer = setTimeout(function () {
          try {
            controller.abort();
          } catch (err) {
            /* 忽略 */
          }
        }, ICE_TIMEOUT + 200);
      }

      var request;
      try {
        request = fetch('./api/ice', options);
      } catch (err) {
        finish(ICE_FALLBACK);
        return;
      }
      if (!request || typeof request.then !== 'function') {
        finish(ICE_FALLBACK);
        return;
      }
      request.then(function (response) {
        if (!response || !response.ok) return null;
        return response.json().catch(function () {
          return null;
        });
      }).then(function (data) {
        finish(data && data.iceServers ? data.iceServers : null);
      }).catch(function () {
        finish(ICE_FALLBACK);
      });
    });
  }

  function normalizeIceServers(list) {
    if (!list || typeof list.length !== 'number') return [];
    var out = [];
    for (var i = 0; i < list.length && out.length < 8; i += 1) {
      var item = list[i];
      var entry = null;
      if (typeof item === 'string') {
        entry = { urls: item };
      } else if (item && typeof item === 'object') {
        entry = {};
        if (typeof item.urls === 'string') {
          entry.urls = item.urls;
        } else if (item.urls && typeof item.urls.length === 'number') {
          entry.urls = Array.prototype.slice.call(item.urls, 0, 8).filter(function (url) {
            return typeof url === 'string';
          });
        }
        if (!entry.urls) continue;
        if (typeof item.username === 'string') entry.username = item.username;
        if (typeof item.credential === 'string') entry.credential = item.credential;
      }
      if (!entry) continue;

      var urls = typeof entry.urls === 'string' ? [entry.urls] : entry.urls;
      var safeUrls = urls.filter(function (url) {
        return /^(stun|stuns|turn|turns):/i.test(String(url || ''));
      });
      if (!safeUrls.length) continue;
      entry.urls = typeof entry.urls === 'string' ? safeUrls[0] : safeUrls;
      var isTurn = safeUrls.some(function (url) {
        return /^turns?:/i.test(url);
      });
      if (isTurn && (!entry.username || !entry.credential)) continue;
      out.push(entry);
    }
    return out;
  }

  /* ------------------------------------------------------------------ */
  /* RTCPeerConnection                                                  */
  /* ------------------------------------------------------------------ */

  function ensureLocalTracks() {
    if (!pc || !localStream || typeof localStream.getAudioTracks !== 'function') return;
    var tracks = localStream.getAudioTracks();
    try {
      var senders = pc.getSenders ? pc.getSenders() : [];
      var hasTrack = senders.some(function (sender) {
        return sender && sender.track;
      });
      if (hasTrack) return;
    } catch (err) {
      /* 忽略 */
    }
    tracks.forEach(function (track) {
      try {
        pc.addTrack(track, localStream);
      } catch (err) {
        /* 忽略 */
      }
    });
  }

  function ensurePeerConnection() {
    if (pc && pc.signalingState !== 'closed') {
      ensureLocalTracks();
      return pc;
    }
    if (typeof window.RTCPeerConnection !== 'function') {
      var unsupported = new Error('rtc_unsupported');
      unsupported.name = 'NotSupportedError';
      throw unsupported;
    }
    pc = null;
    pendingCandidates = [];
    var configuration = {
      iceServers: iceServers && iceServers.length ? iceServers : ICE_FALLBACK.slice(),
      iceCandidatePoolSize: 0
    };
    var connection = null;
    try {
      connection = new window.RTCPeerConnection(configuration);
    } catch (err) {
      // 凭证/URL 异常时退回纯 STUN
      configuration.iceServers = ICE_FALLBACK.slice();
      connection = new window.RTCPeerConnection(configuration);
    }
    pc = connection;

    connection.onicecandidate = function (event) {
      if (!event || !event.candidate) return;
      var candidate = event.candidate;
      try {
        if (typeof candidate.type === 'string' && st.iceTypes.indexOf(candidate.type) === -1) {
          st.iceTypes.push(candidate.type);
        }
      } catch (err) {
        /* 忽略 */
      }
      var payload;
      try {
        payload = typeof candidate.toJSON === 'function' ? candidate.toJSON() : candidate;
      } catch (err) {
        payload = { candidate: String(candidate.candidate || '') };
      }
      sendSignal({ type: 'ice', candidate: payload }, { quiet: true });
    };

    connection.ontrack = function (event) {
      try {
        var stream = event && event.streams && event.streams[0] ? event.streams[0] : null;
        if (!stream && event && event.track && typeof window.MediaStream === 'function') {
          stream = new window.MediaStream([event.track]);
        }
        if (!stream) return;
        remoteStream = stream;
        if (ui.audio) {
          ui.audio.srcObject = stream;
          ui.audio.muted = false;
          tryPlayRemote();
        }
        if (meters.remote) teardownMeter(meters.remote);
        meters.remote = setupMeter(stream);
        startMeterLoop();
        render();
      } catch (err) {
        /* 远端渲染失败不致命 */
      }
    };

    connection.onconnectionstatechange = function () {
      if (pc !== connection) return;
      handleConnectionState(connection.connectionState);
    };

    connection.oniceconnectionstatechange = function () {
      if (pc !== connection) return;
      st.iceConnectionState = connection.iceConnectionState || 'unknown';
      if (connection.iceConnectionState === 'failed') scheduleRetry('ice_failed');
      render();
    };

    ensureLocalTracks();
    st.connectionState = 'new';
    st.iceConnectionState = 'new';
    return connection;
  }

  function handleConnectionState(nextState) {
    st.connectionState = nextState || 'unknown';
    if (nextState === 'connected') {
      onConnected();
    } else if (nextState === 'failed') {
      scheduleRetry('connection_failed');
    } else if (nextState === 'disconnected') {
      st.connected = false;
      clearTimer('offer');
      if (!timers.disconnect) {
        timers.disconnect = setTimeout(function () {
          timers.disconnect = 0;
          if (!pc) return;
          var cs = pc.connectionState;
          var ics = pc.iceConnectionState;
          if (cs === 'disconnected' || cs === 'failed' || ics === 'disconnected' || ics === 'failed') {
            scheduleRetry('disconnected');
          }
        }, DISCONNECT_GRACE);
      }
    } else if (nextState === 'closed') {
      st.connected = false;
    }
    render();
  }

  function onConnected() {
    st.connected = true;
    st.retries = 0;
    st.reconnecting = false;
    st.error = '';
    st.peerOffline = false;
    clearTimer('offer');
    clearTimer('disconnect');
    tryPlayRemote();
    render();
    // 连接成功后同步一次静音状态（重连时对方可能不知道）
    sendVoiceState({ quiet: true });
  }

  function scheduleReoffer(delay) {
    if (!st.active || st.connected || !st.peerConnected) return;
    clearTimer('nudge');
    timers.nudge = setTimeout(function () {
      timers.nudge = 0;
      if (!st.active || st.connected || !st.remoteActive) return;
      if (selfColor === 1) startOffer();
      else sendVoiceState({ quiet: true });
      armConnectWatchdog(CONNECT_TIMEOUT);
    }, delay || 600);
  }

  function scheduleRetry(reason) {
    if (!st.active || timers.retry) return;
    if (st.retries >= MAX_RETRIES) {
      failVoice(reason);
      return;
    }
    st.retries += 1;
    st.reconnecting = true;
    st.connected = false;
    st.error = '';
    clearTimer('disconnect');
    clearTimer('offer');
    negotiation.offering = false;
    negotiation.answering = false;
    teardownPeer();
    render();
    if (st.retries === 1) notifyThrottled('retry', '语音连接中断，正在自动重连…', 'info', 10000);
    timers.retry = setTimeout(function () {
      timers.retry = 0;
      if (!st.active || !st.visible) return;
      st.reconnecting = false;
      try {
        ensurePeerConnection();
      } catch (err) {
        failVoice('retry_failed');
        return;
      }
      sendVoiceState({ quiet: true });
      if (selfColor === 1 && st.remoteActive) startOffer();
      armConnectWatchdog(CONNECT_TIMEOUT);
      render();
    }, RETRY_DELAY);
  }

  function failVoice(reason) {
    if (!st.active) return;
    var wasActive = st.active;
    joinToken += 1;
    clearTimers();
    teardownPeer();
    stopMeters();
    stopLocalStream();
    closeAudioContext();
    st.active = false;
    st.joining = false;
    st.muted = false;
    st.remoteMuted = false;
    st.connected = false;
    st.reconnecting = false;
    st.retries = 0;
    st.error = 'connect_failed';
    st.connectionState = 'failed';
    st.iceConnectionState = 'failed';
    if (wasActive) sendSignal({ type: 'bye' }, { quiet: true });
    render();
    notifyThrottled('fail', '语音连接失败，请检查网络后重试', 'error', 6000);
  }

  function armConnectWatchdog(timeout) {
    clearTimer('offer');
    if (!st.active) return;
    timers.offer = setTimeout(function () {
      timers.offer = 0;
      if (!st.active || st.connected || !st.remoteActive || st.joining) return;
      scheduleRetry('timeout');
    }, timeout || CONNECT_TIMEOUT);
  }

  /* ------------------------------------------------------------------ */
  /* 协商：offer / answer / ice                                          */
  /* ------------------------------------------------------------------ */

  function startOffer(force) {
    if (!st.active || st.joining || selfColor !== 1 || !st.remoteActive) return;
    var connection;
    try {
      connection = ensurePeerConnection();
    } catch (err) {
      failVoice('rtc_unsupported');
      return;
    }
    if (!connection) return;
    if (connection.signalingState !== 'stable') {
      if (!force) return;
      teardownPeer();
      try {
        connection = ensurePeerConnection();
      } catch (err) {
        failVoice('rtc_unsupported');
        return;
      }
    }
    if (negotiation.offering) return;
    negotiation.offering = true;
    var current = connection;
    current.createOffer({ offerToReceiveAudio: true }).then(function (offer) {
      if (!st.active || pc !== current) {
        negotiation.offering = false;
        return null;
      }
      return current.setLocalDescription(offer).then(function () {
        negotiation.offering = false;
        sendSignal({ type: 'offer', sdp: String((offer && offer.sdp) || '') }, { quiet: true });
        armConnectWatchdog(CONNECT_TIMEOUT);
      });
    }).catch(function () {
      negotiation.offering = false;
      if (!st.active) return;
      scheduleRetry('offer_failed');
    });
  }

  function handleOffer(data) {
    var sdp = data && typeof data.sdp === 'string' ? data.sdp : '';
    if (!sdp) return;
    var connection;
    try {
      connection = ensurePeerConnection();
    } catch (err) {
      failVoice('rtc_unsupported');
      return;
    }
    if (!connection || negotiation.answering) return;
    // 收到重复 offer 或事务冲突：重建后应答
    if (connection.signalingState === 'have-local-offer' || connection.signalingState === 'have-remote-offer') {
      teardownPeer();
      try {
        connection = ensurePeerConnection();
      } catch (err) {
        failVoice('rtc_unsupported');
        return;
      }
    }
    negotiation.answering = true;
    var current = connection;
    current.setRemoteDescription({ type: 'offer', sdp: sdp }).then(function () {
      flushCandidates();
      return current.createAnswer();
    }).then(function (answer) {
      if (!st.active || pc !== current) {
        negotiation.answering = false;
        return null;
      }
      return current.setLocalDescription(answer).then(function () {
        negotiation.answering = false;
        sendSignal({ type: 'answer', sdp: String((answer && answer.sdp) || '') }, { quiet: true });
        armConnectWatchdog(CONNECT_TIMEOUT);
      });
    }).catch(function () {
      negotiation.answering = false;
      if (!st.active) return;
      scheduleRetry('answer_failed');
    });
  }

  function handleAnswer(data) {
    var sdp = data && typeof data.sdp === 'string' ? data.sdp : '';
    if (!sdp || !pc || !st.active) return;
    if (pc.signalingState !== 'have-local-offer') return;
    var current = pc;
    current.setRemoteDescription({ type: 'answer', sdp: sdp }).then(function () {
      flushCandidates();
      armConnectWatchdog(CONNECT_TIMEOUT);
      render();
    }).catch(function () {
      if (!st.active) return;
      scheduleRetry('answer_apply_failed');
    });
  }

  function handleRemoteIce(data) {
    if (!st.active) return;
    var candidate = data && data.candidate;
    if (!candidate) return;
    if (typeof candidate === 'string') candidate = { candidate: candidate };
    if (!pc || !pc.remoteDescription || !pc.remoteDescription.type) {
      if (pendingCandidates.length < 200) pendingCandidates.push(candidate);
      return;
    }
    addCandidate(pc, candidate);
  }

  function addCandidate(connection, candidate) {
    try {
      var result = connection.addIceCandidate(candidate);
      if (result && typeof result.catch === 'function') result.catch(noop);
    } catch (err) {
      /* 单个 candidate 失败忽略，ICE 会继续 */
    }
  }

  function flushCandidates() {
    if (!pc || !pc.remoteDescription || !pc.remoteDescription.type) return;
    var buffered = pendingCandidates;
    pendingCandidates = [];
    buffered.forEach(function (candidate) {
      addCandidate(pc, candidate);
    });
  }

  /* ------------------------------------------------------------------ */
  /* 远端语音状态                                                        */
  /* ------------------------------------------------------------------ */

  function handleRemoteVoice(data) {
    var active = !data || data.active !== false;
    var muted = !!(data && data.muted);
    st.remoteActive = active;
    st.remoteMuted = active && muted;
    st.peerLeft = !active;
    if (active) st.peerOffline = false;
    if (!active) {
      teardownPeer();
      clearTimers();
      negotiation.offering = false;
      negotiation.answering = false;
      st.connected = false;
      st.connectionState = 'closed';
      st.iceConnectionState = 'closed';
      st.reconnecting = false;
      st.retries = 0;
      setSpeaking('remote', false);
      render();
      return;
    }
    render();
    if (!st.active || st.joining) return;
    if (st.connected) return;
    armConnectWatchdog(CONNECT_TIMEOUT);
    if (selfColor === 1) {
      if (!pc || pc.signalingState === 'stable') startOffer();
    }
  }

  /* ------------------------------------------------------------------ */
  /* 信令发送                                                           */
  /* ------------------------------------------------------------------ */

  function sendVoiceState(options) {
    return sendSignal({ type: 'voice', active: !!st.active, muted: !!st.muted }, options);
  }

  function sendSignal(data, options) {
    options = options || {};
    if (!bridge || !data) return Promise.resolve(false);
    // 已知对手离线（无 SSE 连接）时不再发 ICE candidate，避免对方离开瞬间刷出一串 400 peer_offline；
    // offer/voice/bye 仍按需尝试一次，失败后由 updateRoom 的对端在线状态驱动恢复。
    if (data.type === 'ice' && (st.peerOffline || !st.peerConnected)) return Promise.resolve(false);
    // 优先用 bridge 实时值；离开房间时 bridge 可能已清空，回退到最后一次成功使用的房间/凭证，
    // 保证 stop() 仍能尽力把 bye 送给仍在房间的对手。
    var room = readBridge('getRoom') || roomId || signalCache.room;
    var token = readBridge('getToken') || signalCache.token;
    if (!room || !token) return Promise.resolve(false);
    signalCache.room = room;
    signalCache.token = token;
    var body = { roomId: room, token: token, data: data };
    var request;
    try {
      if (typeof bridge.apiPost === 'function') {
        request = bridge.apiPost('./api/rtc', body);
      } else {
        request = fetch('./api/rtc', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify(body),
          cache: 'no-store'
        }).then(function (response) {
          if (!response || !response.ok) {
            var error = new Error('http_' + (response ? response.status : '0'));
            error.status = response ? response.status : 0;
            throw error;
          }
          return response.json().catch(function () {
            return {};
          });
        });
      }
    } catch (err) {
      request = Promise.reject(err);
    }
    if (!request || typeof request.then !== 'function') request = Promise.resolve({ ok: true });
    return request.then(function () {
      if (st.peerOffline) {
        st.peerOffline = false;
        render();
      }
      return true;
    }).catch(function (err) {
      handleSignalError(err, data, options);
      return false;
    });
  }

  function handleSignalError(err, data, options) {
    var code = err && (err.code || err.error || err.name) ? String(err.code || err.error || err.name) : '';
    var quiet = !!(options && options.quiet);
    if (code === 'not_player') {
      // 座位失效/被转观战：安静退出语音，避免残留麦克风
      notifyThrottled('not_player', '已不是本局玩家，语音已退出', 'info', 10000);
      leaveVoice(false);
      return;
    }
    if (code === 'invalid_signal' || code === 'wrong_game') return;
    if (code === 'peer_offline') {
      st.peerOffline = true;
      render();
      // 对手整局离线（SSE 断开）时不反复试探；等 updateRoom 发现在线后再补协商
      if (!st.peerConnected) return;
      if (!quiet) notifyThrottled('peer_offline', '对方网络尚未就绪，正在重试…', 'info', 12000);
      if (st.active) scheduleReoffer(2500);
      return;
    }
    // 网络错误 / 未知错误：延迟重试协商
    if (st.active) {
      if (!quiet) notifyThrottled('signal_net', '语音信令发送失败，正在重试…', 'info', 12000);
      scheduleReoffer(3000);
    }
  }

  /* ------------------------------------------------------------------ */
  /* 音频上下文 / 说话检测                                               */
  /* ------------------------------------------------------------------ */

  function ensureAudioContext() {
    if (audioCtx) return audioCtx;
    var Ctor = window.AudioContext || window.webkitAudioContext;
    if (typeof Ctor !== 'function') return null;
    try {
      audioCtx = new Ctor();
    } catch (err) {
      audioCtx = null;
      return null;
    }
    if (audioCtx.state === 'suspended' && typeof audioCtx.resume === 'function') {
      try {
        var resumed = audioCtx.resume();
        if (resumed && typeof resumed.catch === 'function') resumed.catch(noop);
      } catch (err) {
        /* 忽略 */
      }
    }
    return audioCtx;
  }

  function closeAudioContext() {
    var context = audioCtx;
    audioCtx = null;
    if (!context) return;
    try {
      var closed = context.close();
      if (closed && typeof closed.catch === 'function') closed.catch(noop);
    } catch (err) {
      /* 忽略 */
    }
  }

  function setupMeter(stream) {
    var context = ensureAudioContext();
    if (!context || !stream) return null;
    try {
      var source = context.createMediaStreamSource(stream);
      var analyser = context.createAnalyser();
      analyser.fftSize = 512;
      analyser.smoothingTimeConstant = 0.55;
      source.connect(analyser);
      return {
        source: source,
        analyser: analyser,
        data: new Uint8Array(analyser.fftSize),
        lastLoud: 0
      };
    } catch (err) {
      return null;
    }
  }

  function teardownMeter(meter) {
    if (!meter) return;
    try {
      meter.source.disconnect();
    } catch (err) {
      /* 忽略 */
    }
    try {
      meter.analyser.disconnect();
    } catch (err) {
      /* 忽略 */
    }
  }

  function startMeterLoop() {
    if (meterRaf) return;
    var tick = function () {
      meterRaf = 0;
      if (!st.active) return;
      sampleMeter(meters.local, 'local');
      sampleMeter(meters.remote, 'remote');
      meterRaf = window.requestAnimationFrame(tick);
    };
    meterRaf = window.requestAnimationFrame(tick);
  }

  function stopMeterLoop() {
    if (meterRaf) {
      try {
        window.cancelAnimationFrame(meterRaf);
      } catch (err) {
        /* 忽略 */
      }
      meterRaf = 0;
    }
  }

  function stopMeters() {
    stopMeterLoop();
    teardownMeter(meters.local);
    teardownMeter(meters.remote);
    meters.local = null;
    meters.remote = null;
  }

  function sampleMeter(meter, kind) {
    if (!meter || !meter.analyser) {
      setSpeaking(kind, false);
      return;
    }
    var samples = meter.data;
    var loud = 0;
    try {
      meter.analyser.getByteTimeDomainData(samples);
      var sum = 0;
      for (var i = 0; i < samples.length; i += 1) {
        var value = (samples[i] - 128) / 128;
        sum += value * value;
      }
      loud = Math.sqrt(sum / samples.length);
    } catch (err) {
      setSpeaking(kind, false);
      return;
    }
    var now = window.performance && window.performance.now ? window.performance.now() : Date.now();
    if (loud > SPEAK_THRESHOLD) meter.lastLoud = now;
    var speaking = loud > SPEAK_THRESHOLD || now - meter.lastLoud < SPEAK_HOLD;
    setSpeaking(kind, speaking);
  }

  function setSpeaking(kind, speaking) {
    var on = !!speaking;
    if (kind === 'local') {
      if (on && st.muted) on = false;
      if (st.localSpeaking === on) return;
      st.localSpeaking = on;
      if (ui.localDot) {
        ui.localDot.classList.toggle('is-on', !!(on && st.active));
      }
    } else {
      if (on && st.remoteMuted) on = false;
      if (st.remoteSpeaking === on) return;
      st.remoteSpeaking = on;
      if (ui.remoteDot) {
        ui.remoteDot.classList.toggle('is-on', !!(on && st.active && st.remoteActive));
      }
    }
  }

  /* ------------------------------------------------------------------ */
  /* 远端音频播放                                                        */
  /* ------------------------------------------------------------------ */

  function tryPlayRemote() {
    var audio = ui.audio;
    if (!audio || !audio.srcObject) return;
    var play;
    try {
      play = audio.play();
    } catch (err) {
      armAudioUnlock();
      return;
    }
    if (play && typeof play.catch === 'function') {
      play.catch(function () {
        armAudioUnlock();
      });
    }
  }

  function armAudioUnlock() {
    if (audioUnlockArmed) return;
    audioUnlockArmed = true;
    audioUnlockHandler = function () {
      removeAudioUnlock();
      tryPlayRemote();
    };
    try {
      document.addEventListener('pointerdown', audioUnlockHandler, true);
    } catch (err) {
      audioUnlockArmed = false;
    }
  }

  function removeAudioUnlock() {
    if (!audioUnlockArmed) return;
    audioUnlockArmed = false;
    if (audioUnlockHandler) {
      try {
        document.removeEventListener('pointerdown', audioUnlockHandler, true);
      } catch (err) {
        /* 忽略 */
      }
      audioUnlockHandler = null;
    }
  }

  /* ------------------------------------------------------------------ */
  /* 资源清理                                                           */
  /* ------------------------------------------------------------------ */

  function teardownPeer() {
    clearTimer('disconnect');
    clearTimer('offer');
    clearTimer('nudge');
    negotiation.offering = false;
    negotiation.answering = false;
    pendingCandidates = [];
    var connection = pc;
    pc = null;
    if (connection) {
      try {
        connection.onicecandidate = null;
        connection.ontrack = null;
        connection.onconnectionstatechange = null;
        connection.oniceconnectionstatechange = null;
      } catch (err) {
        /* 忽略 */
      }
      try {
        connection.close();
      } catch (err) {
        /* 忽略 */
      }
    }
    st.connected = false;
    st.connectionState = 'closed';
    st.iceConnectionState = 'closed';
    st.localSpeaking = false;
    st.remoteSpeaking = false;
    remoteStream = null;
    if (meters.remote) {
      teardownMeter(meters.remote);
      meters.remote = null;
    }
    stopMeterLoop();
    if (ui.audio) {
      try {
        ui.audio.pause();
      } catch (err) {
        /* 忽略 */
      }
      try {
        ui.audio.srcObject = null;
      } catch (err) {
        /* 忽略 */
      }
    }
    if (ui.localDot) ui.localDot.classList.remove('is-on');
    if (ui.remoteDot) ui.remoteDot.classList.remove('is-on');
  }

  function stopLocalStream() {
    if (meters.local) {
      teardownMeter(meters.local);
      meters.local = null;
    }
    var stream = localStream;
    localStream = null;
    stopStream(stream);
  }

  function hardReset() {
    joinToken += 1;
    clearTimers();
    if (mountTimer) {
      clearTimeout(mountTimer);
      mountTimer = 0;
    }
    mountAttempts = 0;
    teardownPeer();
    stopMeters();
    stopLocalStream();
    closeAudioContext();
    removeDom();
    resetState();
    iceServers = null;
    roomId = '';
    selfColor = 0;
    lastNotifyAt = {};
    signalCache = { room: '', token: '' };
  }

  function peerSeatConnected(roomState) {
    if (!roomState || !roomState.players || !selfColor) return true;
    var key = selfColor === 1 ? 'white' : 'black';
    var seat = roomState.players[key];
    if (!seat) return false;
    return seat.connected !== false;
  }

  /* ------------------------------------------------------------------ */
  /* 导出                                                               */
  /* ------------------------------------------------------------------ */

  window.VOICE = {
    __voiceModule: true,
    init: function (bridgeObj) {
      try {
        init(bridgeObj);
      } catch (err) {
        /* 初始化失败不影响游戏 */
      }
    },
    updateRoom: function (roomState, color) {
      try {
        updateRoom(roomState, color);
      } catch (err) {
        /* 状态更新失败不影响游戏 */
      }
    },
    onSignal: function (payload) {
      try {
        onSignal(payload);
      } catch (err) {
        /* 信令异常不影响游戏 */
      }
    },
    stop: function () {
      try {
        stop();
      } catch (err) {
        try {
          hardReset();
        } catch (resetErr) {
          /* 忽略 */
        }
      }
    },
    getState: getState
  };
})();
