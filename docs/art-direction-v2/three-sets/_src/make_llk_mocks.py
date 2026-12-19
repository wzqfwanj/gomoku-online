# -*- coding: utf-8 -*-
"""Generate LLK (连连看) page mocks for B paper / E1 watercolor / clay (day/night) + screenshots.
Run: python make_llk_mocks.py
"""
from pathlib import Path
import json
ts = Path(__file__).resolve().parent.parent
PAGE = "llk"

# palette vars per set (day / night)
VARS = {
    "b-paper": dict(
        day="--ink:#35261C;--muted:#7B6552;--soft:#9A836C;--card:#FFF9EC;--card2:#F7EAD3;--line:#D9BB8E;--line2:#C7A273;--accent:#B93B52;--accent2:#8E2A3D;--forest:#3F7355;--honey:#E2A93B;--berry:#C46066;--field:#FFFDF6;--btnink:#FFF8EC;--bg:#F6ECD7;--hill1:#E3ECCB;--hill2:#C8DFB1;--hill3:#A8CE96;--hill4:#88B985;--tile:#FFFBF1;--tileline:#D9BB8E;",
        night="--ink:#F8EBD2;--muted:#CDBDA6;--soft:#A99A88;--card:#2A2445;--card2:#342D58;--line:#61538D;--line2:#8C7EC2;--accent:#F194A6;--accent2:#E27188;--forest:#8FD3B0;--honey:#F6C77A;--berry:#D57A8A;--field:#332C57;--btnink:#FFF4EC;--bg:#1A1735;--hill1:#2D2B59;--hill2:#25264E;--hill3:#1E2044;--hill4:#171A36;--tile:#2E2752;--tileline:#61538D;",
        title="B 纸艺版", edition="B PAPERCRAFT", style="paper",
    ),
    "e1-watercolor": dict(
        day="--ink:#3F3126;--muted:#7D6A57;--soft:#9C8973;--card:#FFF9EE;--card2:#F7ECDA;--line:#DCC7A6;--line2:#C8AE86;--accent:#B4533A;--accent2:#91402B;--forest:#5E7F58;--honey:#E9B45B;--berry:#C46066;--field:#FFFDF8;--btnink:#FFF8EC;--bg:#F7EFDF;--hill1:#E9E0C8;--hill2:#D8DCBE;--hill3:#C6D3AF;--hill4:#B4C59E;--tile:#FFFCF4;--tileline:#DCC7A6;",
        night="--ink:#F8EBD2;--muted:#CDBDA6;--soft:#A99A88;--card:#262040;--card2:#30294F;--line:#5A4C82;--line2:#8C7EC2;--accent:#F194A6;--accent2:#E27188;--forest:#8FD3B0;--honey:#F6C77A;--berry:#D57A8A;--field:#322B54;--btnink:#FFF4EC;--bg:#16142E;--hill1:#2B2850;--hill2:#232146;--hill3:#1C1A3C;--hill4:#151432;--tile:#2B2449;--tileline:#5A4C82;",
        title="E1 水彩版", edition="E1 WATERCOLOR", style="watercolor",
    ),
    "clay": dict(
        day="--ink:#3B2A20;--muted:#7F6552;--soft:#A08872;--card:#FFF7E9;--card2:#FAE9D2;--line:#E4C9A4;--line2:#D0AD82;--accent:#C8683F;--accent2:#9E4A2A;--forest:#5C8263;--honey:#F0B85A;--berry:#C87878;--field:#FFFDF7;--btnink:#FFF9EE;--bg:#F7EBD8;--hill1:#F3D5B4;--hill2:#EDC49E;--hill3:#E4B58A;--hill4:#D9A57A;--tile:#FFF7E9;--tileline:#D9B488;",
        night="--ink:#FBF1DD;--muted:#D1C0AA;--soft:#AD9C8E;--card:#2E2750;--card2:#393060;--line:#655691;--line2:#9080C4;--accent:#F5A27A;--accent2:#E6825C;--forest:#9AD8B6;--honey:#FFD58A;--berry:#D78A8A;--field:#39305F;--btnink:#FFF6EC;--bg:#1B1840;--hill1:#3A3163;--hill2:#2E2A56;--hill3:#24234B;--hill4:#1B1B3C;--tile:#2E2750;--tileline:#655691;",
        title="粘土版", edition="HANDMADE CLAY", style="clay",
    ),
}

TILE_SEQ = [1, 2, 3, 4, 5, 6, 1, 7, 8, 2, 5, 3, 6, 8, 7, 4]
DONE = {8, 13, 5, 12}   # pair 8 & pair 6 finished
SEL = {0, 6}           # pair 1 selected

HILLS_B = '''<svg class="hills" viewBox="0 0 1440 900" preserveAspectRatio="none" aria-hidden="true">
    <path d="M0,604 C200,540 380,640 600,600 C830,560 980,652 1200,600 C1310,574 1390,592 1440,612 L1440,900 L0,900Z" fill="var(--hill1)"/>
    <path d="M0,700 C210,640 420,718 640,690 C880,660 1060,742 1250,694 C1350,668 1410,686 1440,700 L1440,900 L0,900Z" fill="var(--hill2)"/>
    <path d="M0,790 C220,744 450,806 700,778 C940,752 1140,816 1440,772 L1440,900 L0,900Z" fill="var(--hill3)"/>
    <path d="M0,852 C250,816 480,864 760,840 C1040,816 1240,864 1440,834 L1440,900 L0,900Z" fill="var(--hill4)"/>
  </svg>'''
HILLS_CLAY = '''<svg class="hills" viewBox="0 0 1440 900" preserveAspectRatio="none" aria-hidden="true">
    <path d="M0,588 C170,505 360,560 580,545 C800,530 980,640 1210,590 C1330,563 1400,575 1440,595 L1440,900 L0,900Z" fill="var(--hill1)"/>
    <ellipse cx="230" cy="720" rx="420" ry="190" fill="var(--hill2)"/>
    <ellipse cx="700" cy="782" rx="500" ry="190" fill="var(--hill3)"/>
    <ellipse cx="1180" cy="740" rx="420" ry="180" fill="var(--hill2)"/>
    <rect x="0" y="820" width="1440" height="90" fill="var(--hill4)"/>
  </svg>'''

BASE = r'''<!doctype html>
<html lang="zh-CN" data-theme="day">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1440, initial-scale=1">
<title>__TITLE__ · 连连看页样张 · 联机小游戏</title>
<link rel="stylesheet" href="../../../../../web/assets/fonts/lxgw/lxgwwenkai-regular.css">
<link rel="stylesheet" href="../../../../../web/assets/fonts/lxgw/lxgwwenkai-bold.css">
<style>
@font-face{font-family:'Noto Serif SC';src:url('../../../../../web/assets/e1/NotoSerifSC-Bold-subset.woff2') format('woff2');font-weight:700 900;font-display:swap}
@font-face{font-family:'Noto Serif SC';src:url('../../../../../web/assets/e1/NotoSerifSC-SemiBold-subset.woff2') format('woff2');font-weight:500 600;font-display:swap}
:root{__VARS_DAY__}
html[data-theme="night"]{__VARS_NIGHT__}
*{box-sizing:border-box}
html,body{margin:0;width:1440px;height:900px;overflow:hidden}
body{font-family:'LXGW WenKai','Microsoft YaHei',sans-serif;color:var(--ink);width:1440px;height:900px;position:relative;background:var(--bg);overflow:hidden}
.only-night{display:none!important}
html[data-theme="night"] .only-day{display:none!important}
html[data-theme="night"] .only-night{display:block!important}
.serif{font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-weight:700}
/* backdrop */
.bg{position:absolute;inset:0;overflow:hidden;z-index:0;background:var(--bg)}
.bgimg{position:absolute;inset:0;width:1440px;height:900px;object-fit:cover}
.bg .grain{position:absolute;inset:0;background-image:url('../_gen/assets/paper-grain.webp');background-size:420px;opacity:.26;mix-blend-mode:multiply;pointer-events:none}
html[data-theme="night"] .bg .grain{opacity:.13;mix-blend-mode:soft-light}
.hills{position:absolute;left:0;bottom:0;width:1440px;height:900px}
.asset{position:absolute;filter:drop-shadow(0 20px 18px var(--shadow));z-index:3}
.asset-fox{left:34px;bottom:56px;width:250px}
.asset-forest{right:16px;bottom:86px;width:278px}
.tape{position:absolute;width:104px;height:26px;background:repeating-linear-gradient(90deg,var(--tape1) 0 13px,var(--tape2) 13px 26px);opacity:.9;box-shadow:0 3px 6px rgba(60,40,20,.18);transform:rotate(-24deg);z-index:6;border-left:2px dotted rgba(255,255,255,.6);border-right:2px dotted rgba(255,255,255,.6)}
.star{position:absolute;border-radius:50%;background:#FFE5A8;opacity:.85;box-shadow:0 0 8px #FFE5A8}
.firefly{position:absolute;border-radius:50%;background:#FFE08A;box-shadow:0 0 10px 4px rgba(255,224,138,.55),0 0 26px 10px rgba(255,224,138,.22)}
/* HUD */
.hud{position:absolute;left:34px;right:34px;top:16px;height:78px;background:var(--card);border:1.5px solid var(--line);border-radius:20px;box-shadow:0 18px 34px -24px rgba(60,40,20,.55);z-index:30;display:flex;align-items:center;gap:14px;padding:0 18px;background-image:linear-gradient(180deg,rgba(255,255,255,.42),rgba(255,255,255,0) 55%)}
html[data-theme="night"] .hud{background-image:linear-gradient(180deg,rgba(255,255,255,.07),rgba(255,255,255,0) 55%)}
.brand{display:flex;align-items:center;gap:11px;padding-right:14px;border-right:1px dashed var(--line2);height:48px}
.brand .seal{width:40px;height:40px;border-radius:50%;background:var(--forest);color:#FFF9EC;display:grid;place-items:center;font-family:'Noto Serif SC',serif;font-size:20px;font-weight:700;box-shadow:inset 0 -2px 0 rgba(0,0,0,.18)}
.brand b{display:block;font-family:'Noto Serif SC',serif;font-size:23px;line-height:1.15;font-weight:700;letter-spacing:.4px}
.brand span{display:block;font-size:9px;letter-spacing:2px;color:var(--soft);margin-top:2px}
.chip{height:38px;border-radius:999px;border:1.5px solid var(--line);background:var(--field);display:inline-flex;align-items:center;gap:7px;padding:0 15px;font-size:13.5px;color:var(--muted);white-space:nowrap}
.chip b{color:var(--ink);font-family:'Noto Serif SC',serif;font-size:15px;letter-spacing:1px}
.chip.ghost{background:var(--card);border-style:dashed}
.score{display:flex;align-items:baseline;gap:8px;font-family:'Noto Serif SC',serif;font-size:22px;font-weight:700;margin-left:2px}
.score i{font-style:normal;font-size:12px;color:var(--soft);font-family:'LXGW WenKai',sans-serif}
.score .dot{width:7px;height:7px;border-radius:50%;background:var(--line2);display:inline-block;margin:0 2px}
.hud .right{margin-left:auto;display:flex;align-items:center;gap:12px}
.timer{font-size:13px;color:var(--muted);letter-spacing:.4px}
.thinking{height:38px;border-radius:999px;background:var(--card2);border:1.5px solid var(--line);padding:0 14px;display:inline-flex;align-items:center;gap:7px;font-size:13px;color:var(--ink);font-weight:700;white-space:nowrap}
.thinking .pulse{width:8px;height:8px;border-radius:50%;background:var(--honey);box-shadow:0 0 0 4px color-mix(in srgb,var(--honey) 28%,transparent)}
/* player cards */
.player{position:absolute;top:106px;width:300px;background:var(--card);border:1.5px solid var(--line);border-radius:20px;padding:11px 14px;z-index:25;display:flex;gap:11px;align-items:center;box-shadow:0 16px 30px -24px rgba(60,40,20,.55);background-image:linear-gradient(180deg,rgba(255,255,255,.38),rgba(255,255,255,0) 60%)}
html[data-theme="night"] .player{background-image:linear-gradient(180deg,rgba(255,255,255,.07),rgba(255,255,255,0) 60%)}
.player.p1{left:34px}.player.p2{right:34px}
.player .ava{width:60px;height:60px;border-radius:50%;overflow:hidden;flex:0 0 60px;border:2px solid var(--line);background:var(--card2)}
.player .ava img{width:100%;height:100%;object-fit:cover;display:block}
.player .pinfo{flex:1;min-width:0}
.player .pname{display:flex;align-items:center;gap:6px;font-family:'Noto Serif SC',serif;font-weight:700;font-size:19px;line-height:1.2;white-space:nowrap}
.player .pname em{font-style:normal;font-size:9.5px;padding:1px 6px;border-radius:999px;background:var(--card2);border:1px solid var(--line);color:var(--muted);font-family:'LXGW WenKai',sans-serif;font-weight:400}
.player .sub{font-size:11.5px;color:var(--muted);margin-top:3px}
.player .prog{font-size:11px;color:var(--forest);margin-top:3px;font-weight:700}
.player .pts{font-size:10.5px;padding:2px 8px;border-radius:999px;background:var(--accent);color:var(--btnink);align-self:flex-start;font-weight:700;white-space:nowrap}
/* notes */
.note{position:absolute;top:238px;z-index:24;background:var(--card);border:1.5px solid var(--line);border-radius:16px;padding:8px 14px;font-size:13px;color:var(--ink);box-shadow:0 12px 24px -18px rgba(60,40,20,.6);max-width:230px;line-height:1.55}
.note b{color:var(--accent);font-family:'Noto Serif SC',serif}
.note.left{left:38px}.note.right{right:38px}
.note::after{content:"";position:absolute;bottom:-7px;width:12px;height:12px;background:var(--card);border-right:1.5px solid var(--line);border-bottom:1.5px solid var(--line);transform:rotate(45deg)}
.note.left::after{left:34px}.note.right::after{right:34px}
/* board panel */
.llk-panel{position:absolute;left:50%;top:170px;transform:translateX(-50%);width:520px;z-index:20;background:color-mix(in srgb,var(--card) 94%,transparent);border:2px solid var(--line);border-radius:26px;padding:15px 22px 17px;box-shadow:0 28px 50px -30px rgba(50,32,14,.62),0 4px 0 -1px var(--line2);background-image:linear-gradient(180deg,rgba(255,255,255,.45),rgba(255,255,255,0) 38%)}
html[data-theme="night"] .llk-panel{background-image:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0) 38%);box-shadow:0 28px 50px -30px rgba(0,0,0,.75),0 4px 0 -1px var(--line2)}
.llk-head{display:flex;align-items:center;gap:9px;margin-bottom:10px}
.llk-head .icon{width:30px;height:30px;border-radius:10px;background:var(--forest);color:#FFF9EC;display:grid;place-items:center;font-size:16px}
.llk-head b{font-family:'Noto Serif SC',serif;font-size:19px;letter-spacing:.4px}
.llk-head span{font-size:10.5px;color:var(--soft);margin-left:auto;letter-spacing:.3px}
.llk-head .left-count{font-size:11px;color:var(--accent);font-weight:700;background:var(--card2);border:1px solid var(--line);border-radius:999px;padding:2px 9px;white-space:nowrap}
.llk-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:9px}
.tile{position:relative;aspect-ratio:1/1;border-radius:15px;background:var(--tile);border:2px solid var(--tileline);box-shadow:0 4px 0 -1px color-mix(in srgb,var(--tileline) 62%,transparent),0 10px 16px -12px rgba(70,44,20,.5);display:grid;place-items:center;overflow:hidden}
.tile img{width:84%;height:84%;object-fit:contain;display:block;pointer-events:none;filter:drop-shadow(0 2px 2px rgba(70,44,20,.18))}
.tile.sel{border-color:var(--accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 32%,transparent),0 6px 0 -1px var(--accent2),0 12px 18px -10px rgba(70,44,20,.55);transform:translateY(-2px)}
.tile.sel::after{content:"";position:absolute;inset:0;border-radius:13px;border:2px dashed var(--accent);opacity:.75;pointer-events:none}
.tile.done{opacity:.26;filter:grayscale(.5);box-shadow:none}
.tile.done::after{content:"✓";position:absolute;inset:0;display:grid;place-items:center;font-size:30px;color:var(--accent);font-weight:700;opacity:.9}
.llk-foot{display:flex;align-items:center;gap:7px;margin-top:10px;font-size:11px;color:var(--muted)}
.llk-foot .hint-dot{width:7px;height:7px;border-radius:50%;background:var(--honey);display:inline-block}
.llk-foot .turn{margin-left:auto;font-weight:700;color:var(--accent)}
/* controls */
.controls{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);display:flex;gap:12px;z-index:28}
.btn{height:46px;min-width:112px;padding:0 22px;border-radius:15px;border:2px solid var(--accent2);background:var(--accent);color:var(--btnink);font-family:'Noto Serif SC',serif;font-weight:700;font-size:16px;letter-spacing:.4px;display:inline-flex;align-items:center;justify-content:center;gap:5px;box-shadow:0 5px 0 -1px var(--accent2),0 10px 18px -10px rgba(60,40,20,.5);white-space:nowrap}
.btn.plain{background:var(--card);color:var(--ink);border-color:var(--line);box-shadow:0 4px 0 -1px var(--line2)}
.btn.ghost{background:transparent;color:var(--muted);border-style:dashed;border-color:var(--line2);box-shadow:none}
.chip-bottom{position:absolute;bottom:14px;z-index:28;height:44px;border-radius:999px;background:var(--card);border:1.5px solid var(--line);padding:0 15px;display:inline-flex;align-items:center;gap:8px;font-size:13px;color:var(--muted);box-shadow:0 12px 22px -18px rgba(60,40,20,.55)}
.chip-bottom.left{left:34px}.chip-bottom.right{right:34px}
.chip-bottom .disc{width:28px;height:28px;border-radius:50%;background:var(--forest);display:grid;place-items:center;color:#FFF8EC;flex:0 0 28px}
.chip-bottom .disc svg{width:11px;height:11px}
.chip-bottom b{color:var(--ink);font-family:'Noto Serif SC',serif;font-size:13px}
.chip-bottom .bars{display:inline-flex;align-items:flex-end;gap:2px;height:13px}.chip-bottom .bars i{width:3px;background:var(--honey);border-radius:1px;display:block}
/* style variants */
body.set-b-paper .llk-panel{border-radius:22px}
body.set-b-paper .tile{border-radius:13px}
body.set-b-paper .tape{display:block}
body.set-clay .tape{display:none}
body.set-clay .llk-panel{border-radius:30px;border-width:2.5px}
body.set-clay .tile{border-radius:20px;box-shadow:inset 0 3px 0 rgba(255,255,255,.65),0 5px 0 -1px color-mix(in srgb,var(--tileline) 70%,transparent),0 12px 18px -12px rgba(70,44,20,.55)}
body.set-watercolor .llk-panel{border-radius:18px;background:color-mix(in srgb,var(--card) 93%,transparent)}
body.set-e1-watercolor .llk-panel{background:color-mix(in srgb,var(--card) 92%,transparent)}
.set-e1-watercolor .llk-panel{top:366px;width:404px;padding:11px 18px 12px}
.set-e1-watercolor .llk-grid{gap:8px}
.set-e1-watercolor .llk-head b{font-size:15.5px;white-space:nowrap}
.set-e1-watercolor .llk-head span:last-child{display:none}
.set-e1-watercolor .llk-head .left-count{margin-left:auto}
.set-e1-watercolor .stamp{display:none}
.set-e1-watercolor .llk-head span{font-size:9px}
.set-e1-watercolor .llk-head .left-count{font-size:9.5px;padding:2px 7px}
.set-e1-watercolor .llk-foot{font-size:9px;white-space:nowrap;justify-content:space-between}
.set-e1-watercolor .llk-foot .hint-dot{display:none}
.set-e1-watercolor .note{top:224px;font-size:12.5px;max-width:210px}
.badgechar{position:absolute;left:50%;top:110px;transform:translateX(-50%);z-index:29;font-size:11px;color:var(--muted);background:color-mix(in srgb,var(--card) 88%,transparent);border:1px solid var(--line);border-radius:999px;padding:3px 12px;letter-spacing:.3px}
.stamp{position:absolute;left:50%;bottom:72px;transform:translateX(-50%);font-size:10px;color:var(--soft);letter-spacing:.5px;z-index:20;white-space:nowrap}
.scene-bg{position:absolute;inset:0;background:var(--bg);z-index:0}
</style>
</head>
<body class="set-__SETID__">
<div class="bg">
  __BG__
  <div class="grain"></div>
  <div class="only-night">
    <span class="star" style="left:120px;top:150px;width:4px;height:4px"></span><span class="star" style="left:330px;top:190px;width:3px;height:3px"></span>
    <span class="star" style="left:560px;top:140px;width:3px;height:3px"></span><span class="star" style="left:690px;top:210px;width:4px;height:4px"></span>
    <span class="firefly" style="left:150px;top:410px;width:8px;height:8px"></span><span class="firefly" style="left:700px;top:452px;width:7px;height:7px"></span>
    <span class="firefly" style="left:80px;top:700px;width:7px;height:7px"></span>
  </div>
</div>
__SCENE_ASSETS__

<div class="hud">
  <div class="brand"><span class="seal">连</span><div><b>联机小游戏 · 连连看</b><span>ONLINE LINK GAME · __EDITION__</span></div></div>
  <span class="chip">房间 <b>LLK9K2A</b></span>
  <span class="chip ghost">⧉ 复制邀请链接</span>
  <div class="score"><span>阿栗</span><span>1</span><span class="dot"></span><span>1</span><span>小团</span><i>第 2 局 · 三局两胜</i></div>
  <div class="right"><span class="timer">计时 02:41 · 第 11 步</span><span class="thinking"><span class="pulse"></span>小团思考中… 00:18</span></div>
</div>

<div class="player p1"><div class="ava"><img class="only-day" src="__AVA_FOX_DAY__" alt="阿栗"><img class="only-night" src="__AVA_FOX_NIGHT__" alt="阿栗（夜）"></div><div class="pinfo"><div class="pname">阿栗 <em>先手 · 你</em></div><div class="sub">本地玩家 · 共享这一局</div><div class="prog">已消 4 / 16 · 连击 ×1</div></div><span class="pts">得 1 分</span></div>
<div class="player p2"><div class="ava"><img class="only-day" src="__AVA_BUN_DAY__" alt="小团"><img class="only-night" src="__AVA_BUN_NIGHT__" alt="小团（夜）"></div><div class="pinfo"><div class="pname">小团 <em>后手 · 在线</em></div><div class="sub">同桌好友 · 在线</div><div class="prog">已消 2 / 16 · 连击 ×0</div></div><span class="pts">得 1 分</span></div>

<div class="note left"><b>阿栗：</b>找到一对小蘑菇啦，你先看哪里？</div>
<div class="note right"><b>小团：</b>等等，我先看看叶子那边…</div>

<div class="llk-panel">
  <div class="llk-head"><span class="icon">✦</span><b>森林果实 · 连连看</b><span class="left-count">剩 12 块</span><span>把相同的果子连起来 · 双人同盘</span></div>
  <div class="llk-grid">
    __TILES__
  </div>
  <div class="llk-foot"><span class="hint-dot"></span>选中 2 个相同果子，路径可直线/一折/两折相连即可消除<span class="turn">轮到你 · 02:41</span></div>
</div>

<div class="controls">
  <span class="btn">💡 提示（剩 3）</span><span class="btn plain">⇄ 重排（剩 2）</span><span class="btn ghost">返回大厅</span>
</div>
<span class="chip-bottom left"><span class="disc"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span><b>Morning</b><span class="bars"><i style="height:5px"></i><i style="height:9px"></i><i style="height:13px"></i></span></span>
<span class="chip-bottom right">🎙 加入语音 · 与同桌实时聊天</span>
<span class="badgechar">角色一致性：阿栗 / 小团 与主页同一对（character-sheet 对照）· 首轮 mock（非可玩页面）</span>
<span class="stamp">__STAMP__</span>
<script>
var q=new URLSearchParams(location.search);document.documentElement.dataset.theme=(q.get('theme')==='night'?'night':'day');
</script>
</body>
</html>
'''

def build_html(setn):
    cfg = VARS[setn]
    bg = ''
    scene = ''
    if setn == 'e1-watercolor':
        bg = '''<img class="bgimg only-day" src="../_gen/llk-bg-day.png" alt="E1 连连看背景（日）"><img class="bgimg only-night" src="../_gen/llk-bg-night.png" alt="E1 连连看背景（夜）">'''
        ava_fox = ['../../_character-sheet/watercolor/avatar-fox-day.png', '../../_character-sheet/watercolor/avatar-fox-night.png']
        ava_bun = ['../../_character-sheet/watercolor/avatar-tuantuan-day.png', '../../_character-sheet/watercolor/avatar-tuantuan-night.png']
    else:
        base = 'b-paper' if setn == 'b-paper' else 'clay'
        fox = 'b-fox' if base == 'b-paper' else 'clay-fox'
        forest = 'b-mushroom_forest' if base == 'b-paper' else 'clay-forest'
        hills = HILLS_B if base == 'b-paper' else HILLS_CLAY
        tape = '<span class="tape" style="left:290px;top:230px;width:96px;transform:rotate(-24deg)"></span><span class="tape" style="left:180px;bottom:240px;width:82px;transform:rotate(22deg);background:repeating-linear-gradient(90deg,var(--forest) 0 12px,var(--forest) 12px 24px)"></span>' if base == 'b-paper' else ''
        bg = f'{hills}<span class="sun" style="position:absolute;left:596px;top:74px;width:110px;height:110px;border-radius:50%;background:var(--honey);opacity:.28;box-shadow:0 0 60px var(--honey)"></span>'
        scene = f'''<img class="asset asset-fox only-day" src="../_gen/assets/{fox}-day.png" alt="阿栗（日）"><img class="asset asset-fox only-night" src="../_gen/assets/{fox}-night.png" alt="阿栗（夜）">
<img class="asset asset-forest only-day" src="../_gen/assets/{forest}-day.png" alt="森林（日）"><img class="asset asset-forest only-night" src="../_gen/assets/{forest}-night.png" alt="森林（夜）">
{tape}'''
        ava_fox = [f'../_gen/assets/avatar-b-fox-day.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-fox-day.png', f'../_gen/assets/avatar-b-fox-night.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-fox-night.png']
        ava_bun = [f'../_gen/assets/avatar-b-bunny-day.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-bunny-day.png', f'../_gen/assets/avatar-b-bunny-night.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-bunny-night.png']
    tiles = []
    for i, k in enumerate(TILE_SEQ):
        cls = 'tile'
        if i in DONE: cls += ' done'
        if i in SEL: cls += ' sel'
        tiles.append(f'<div class="{cls}"><img src="../_gen/llk/tile-{k:02d}.png" alt="果子 {k}"></div>')
    tiles_html = '\n    '.join(tiles)
    if setn == 'e1-watercolor':
        stamp = '角色一致性修正版 · E1 水彩版 · 连连看页 · 首轮 mock（与主页同一对阿栗/小团；非可玩页面）'
    elif setn == 'b-paper':
        stamp = 'B 纸艺版 · 连连看页 · 首轮 mock（阿栗=既有 B 纸艺狐；小团=临时纸片兔；非可玩页面）'
    else:
        stamp = '粘土版 · 连连看页 · 首轮 mock（阿栗=G0 粘土狐；小团=临时软陶风兔头像；非可玩页面）'
    h = BASE.replace('__TITLE__', cfg['title']).replace('__VARS_DAY__', cfg['day']).replace('__VARS_NIGHT__', cfg['night']) \
        .replace('__BG__', bg).replace('__SCENE_ASSETS__', scene).replace('__EDITION__', cfg['edition']) \
        .replace('__SETID__', setn).replace('__AVA_FOX_DAY__', ava_fox[0]).replace('__AVA_FOX_NIGHT__', ava_fox[1]) \
        .replace('__AVA_BUN_DAY__', ava_bun[0]).replace('__AVA_BUN_NIGHT__', ava_bun[1]).replace('__TILES__', tiles_html) \
        .replace('__STAMP__', stamp)
    out = ts / setn / 'mock' / 'llk.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(h, encoding='utf-8')
    return out

if __name__ == '__main__':
    for s in VARS:
        print('wrote', build_html(s))
