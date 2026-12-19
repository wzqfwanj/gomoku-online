# -*- coding: utf-8 -*-
"""Generate B-paper & Clay home page mockups (day/night via ?theme=night) for three-sets.
Static HTML/CSS mock; assets from three-sets/<set>/_gen/. Run: python make_home_mocks.py
"""
from pathlib import Path
ts = Path(__file__).resolve().parent.parent
# copy B icon/board assets used by home
import shutil
src = ts.parent / "inner-pages" / "gomoku" / "_gen"
bdir = ts / "b-paper" / "_gen" / "assets"
for t in ("day", "night"):
    if (src / "b-board" / f"b-board-{t}.png").exists():
        shutil.copyfile(src / "b-board" / f"b-board-{t}.png", ts / "b-paper" / "_gen" / f"b-board-{t}.png")
    ic = Path("assets-src/blender/out/png/b_paper") / f"b_paper_gomoku_icon_{t}_512.png"
    if ic.exists():
        shutil.copyfile(ic, bdir / f"b-gomoku-icon-{t}.png")

TPL = r'''<!doctype html>
<html lang="zh-CN" data-theme="day">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1440, initial-scale=1">
<title>__TITLE__ · 联机小游戏主页样张</title>
<link rel="stylesheet" href="../../../../../web/assets/fonts/lxgw/lxgwwenkai-regular.css">
<link rel="stylesheet" href="../../../../../web/assets/fonts/lxgw/lxgwwenkai-bold.css">
<style>
@font-face{font-family:'Noto Serif SC';src:url('../../../../../web/assets/e1/NotoSerifSC-Bold-subset.woff2') format('woff2');font-weight:700 900;font-display:swap}
@font-face{font-family:'Noto Serif SC';src:url('../../../../../web/assets/e1/NotoSerifSC-SemiBold-subset.woff2') format('woff2');font-weight:500 600;font-display:swap}
:root{__ROOTVARS__}
html[data-theme="night"]{__NIGHTVARS__}
*{box-sizing:border-box}
html,body{margin:0;width:1440px;height:900px;overflow:hidden}
body{font-family:'LXGW WenKai','Microsoft YaHei',sans-serif;color:var(--ink);width:1440px;height:900px;position:relative;background:var(--bg);overflow:hidden}
.only-night{display:none!important}
html[data-theme="night"] .only-day{display:none!important}
html[data-theme="night"] .only-night{display:block!important}
.serif{font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-weight:700}
/* backdrop */
.bg{position:absolute;inset:0;background:var(--bg-grad);overflow:hidden;z-index:0}
.bg .grain{position:absolute;inset:0;background-image:url('../../../../../web/assets/e1/paper-grain.webp');background-size:420px;opacity:.28;mix-blend-mode:multiply;pointer-events:none}
html[data-theme="night"] .bg .grain{opacity:.14;mix-blend-mode:soft-light}
.hills{position:absolute;left:0;bottom:0;width:1440px;height:900px}
.bg .sun{position:absolute;left:596px;right:auto;top:74px;width:126px;height:126px;border-radius:50%;background:var(--sun);opacity:.92;box-shadow:0 0 0 18px color-mix(in srgb,var(--sun) 32%,transparent),0 0 70px var(--sun)}
html[data-theme="night"] .bg .sun{width:104px;height:104px;left:610px;right:auto;top:86px;box-shadow:0 0 0 15px rgba(255,229,168,.12),0 0 60px rgba(255,229,168,.42)}
.bg .sun::after{content:"";position:absolute;inset:16px;border-radius:50%;background:color-mix(in srgb,var(--sun) 68%,#FFF7E0);opacity:.65}
html[data-theme="night"] .bg .sun::after{inset:10px;background:radial-gradient(circle at 64% 36%,transparent 0 52%,var(--sun) 54%)}
.star{position:absolute;border-radius:50%;background:#FFE5A8;opacity:.85;box-shadow:0 0 8px #FFE5A8}
.firefly{position:absolute;border-radius:50%;background:#FFE08A;box-shadow:0 0 10px 4px rgba(255,224,138,.55),0 0 26px 10px rgba(255,224,138,.22)}
.cloud{position:absolute;background:var(--card);border-radius:999px;opacity:.8;box-shadow:0 6px 0 rgba(160,130,90,.10)}
html[data-theme="night"] .cloud{opacity:.10;box-shadow:none}
.tape{position:absolute;width:112px;height:28px;background:repeating-linear-gradient(90deg,var(--tape) 0 13px,var(--tape2) 13px 26px);opacity:.9;box-shadow:0 3px 6px rgba(60,40,20,.18);transform:rotate(-25deg);z-index:6;border-left:2px dotted rgba(255,255,255,.6);border-right:2px dotted rgba(255,255,255,.6)}
html[data-theme="night"] .tape{opacity:.78}
/* left scene */
.scene{position:absolute;left:0;top:0;width:790px;height:900px;z-index:2;overflow:hidden}
.scene .asset{position:absolute;filter:drop-shadow(0 20px 18px var(--shadow));z-index:3}
.asset-fox{left:56px;bottom:88px;width:__FOXW__}
.asset-forest{right:14px;bottom:108px;width:__FORESTW__}
.asset-board{left:338px;bottom:132px;width:__BOARDW__;z-index:4;filter:drop-shadow(0 24px 20px var(--shadow));transform:rotate(__BOARDROT__)}
.asset-bunny{position:absolute;z-index:6;width:__BUNNYW__;left:__BUNNYL__;bottom:__BUNNYB__;border-radius:50%;overflow:hidden;border:4px solid var(--card);box-shadow:0 0 0 2px var(--line),0 14px 24px -8px var(--shadow);background:var(--card2)}
.asset-bunny img{width:100%;height:100%;display:block;object-fit:cover}
.scene .tape.t1{left:290px;top:230px;width:96px}
.scene .tape.t2{left:150px;bottom:262px;width:82px;transform:rotate(22deg);background:repeating-linear-gradient(90deg,var(--forest) 0 12px,var(--moss2) 12px 24px)}
.scene .tag{position:absolute;left:60px;top:150px;z-index:7;background:var(--card);border:2px solid var(--line);border-radius:14px;padding:8px 14px;font-size:13.5px;box-shadow:var(--panel-shadow);transform:rotate(-2deg);color:var(--ink);max-width:240px;line-height:1.6}
.scene .tag b{font-family:'Noto Serif SC',serif;color:var(--accent);margin-right:4px}
.scene .stamp{position:absolute;left:36px;bottom:22px;z-index:8;font-size:10.5px;letter-spacing:1px;color:var(--soft);background:color-mix(in srgb,var(--card) 82%,transparent);padding:4px 10px;border-radius:999px;border:1px solid var(--line)}
/* right panel */
.panel{position:absolute;right:0;top:0;width:650px;height:900px;z-index:10;background:var(--panel);border-left:2px solid var(--line);box-shadow:-24px 0 40px -28px rgba(60,36,16,.35);padding:44px 58px 32px 56px;display:flex;flex-direction:column}
html[data-theme="night"] .panel{box-shadow:-24px 0 40px -28px rgba(0,0,0,.7)}
.panel .eyebrow{display:flex;align-items:center;gap:8px;font-family:'Noto Serif SC',serif;font-size:12px;letter-spacing:2.6px;color:var(--accent);font-weight:600;margin-bottom:10px}
.panel .eyebrow i{width:8px;height:8px;border-radius:50%;background:var(--accent);display:inline-block}
h1{font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-weight:700;font-size:62px;line-height:1.15;letter-spacing:1px;margin:0 0 8px;color:var(--ink)}
.tagline{font-size:17px;color:var(--muted);margin:0 0 6px;line-height:1.6;letter-spacing:.3px}
.hintline{font-size:11.5px;color:var(--soft);margin:0 0 16px;letter-spacing:.4px}
.games{display:flex;flex-direction:column;gap:2px;margin-top:2px}
.game{display:flex;align-items:center;gap:14px;padding:11px 2px;border-bottom:1px dashed var(--line);text-decoration:none;color:var(--ink)}
.game:last-child{border-bottom:none}
.game .gicon{width:60px;height:60px;flex:0 0 60px;border-radius:16px;overflow:hidden;background:var(--card2);border:1.5px solid var(--line);box-shadow:0 6px 12px -8px var(--shadow);display:grid;place-items:center}
.game .gicon img{width:100%;height:100%;object-fit:cover;display:block}
.game .gicon.css{background:linear-gradient(160deg,var(--tile1),var(--tile2));position:relative}
.game .gicon.css .mini{width:100%;height:100%;display:grid;place-items:center;font-size:27px;line-height:1}
.game .gtxt{flex:1;min-width:0}
.game .gtxt b{display:block;font-family:'Noto Serif SC',serif;font-size:23px;line-height:1.25;font-weight:700}
.game .gtxt span{display:block;font-size:12.5px;color:var(--muted);margin-top:2px}
.game .go{font-family:'Noto Serif SC',serif;font-size:14px;font-weight:700;color:var(--accent);white-space:nowrap;letter-spacing:.3px}
.joinlabel{font-size:14px;color:var(--muted);margin:16px 0 7px}
.joinrow{display:flex;gap:9px}
.joinrow .field{flex:1;height:48px;border-radius:14px;background:var(--field);border:2px solid var(--line);display:flex;align-items:center;padding:0 15px;color:var(--soft);font-size:15px;letter-spacing:2px}
.joinrow .btn{height:48px;padding:0 24px;border-radius:14px;background:var(--accent);color:var(--btnink);border:2px solid var(--accent2);font-family:'Noto Serif SC',serif;font-weight:700;font-size:17px;letter-spacing:.6px;display:inline-flex;align-items:center;gap:6px;box-shadow:0 5px 0 -1px var(--accent2),0 8px 16px -8px var(--shadow);white-space:nowrap}
.panel .notes{font-size:11.5px;color:var(--soft);line-height:1.85;margin-top:12px}
.panel .notes b{color:var(--muted);font-weight:700}
.panel .foot{margin-top:auto;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.pill{display:inline-flex;align-items:center;gap:7px;background:var(--card);border:1.5px solid var(--line);border-radius:999px;padding:7px 14px;font-size:12.5px;color:var(--muted);box-shadow:0 8px 16px -12px var(--shadow)}
.pill b{font-family:'Noto Serif SC',serif;color:var(--ink);font-size:13px}
.pill .disc{width:26px;height:26px;border-radius:50%;background:var(--forest);display:grid;place-items:center;color:#FFF8EC;flex:0 0 26px}
.pill .disc svg{width:11px;height:11px}
.pill.ver{background:var(--accent);color:#FFF8EC;border-color:var(--accent2)}
.pill.ver b{color:#FFF8EC}
.panel .mockstamp{position:absolute;right:26px;bottom:18px;font-size:10.5px;color:var(--soft);letter-spacing:.8px}
.scene .substamp{position:absolute;left:36px;bottom:22px;z-index:8;font-size:10.5px;letter-spacing:1px;color:var(--soft);background:color-mix(in srgb,var(--card) 82%,transparent);padding:4px 10px;border-radius:999px;border:1px solid var(--line)}
</style>
</head>
<body>
<div class="bg">
  __HILLS__
  <div class="sun"></div>
  <div class="cloud" style="left:120px;top:112px;width:120px;height:34px"></div>
  <div class="cloud" style="left:560px;top:96px;width:150px;height:38px"></div>
  <div class="cloud" style="left:660px;top:126px;width:86px;height:26px"></div>
  <div class="only-night">
    <span class="star" style="left:120px;top:150px;width:4px;height:4px"></span>
    <span class="star" style="left:330px;top:190px;width:3px;height:3px"></span>
    <span class="star" style="left:560px;top:140px;width:3px;height:3px"></span>
    <span class="star" style="left:690px;top:210px;width:4px;height:4px"></span>
    <span class="star" style="left:90px;top:300px;width:3px;height:3px"></span>
    <span class="star" style="left:710px;top:340px;width:3px;height:3px"></span>
    <span class="firefly" style="left:150px;top:410px;width:8px;height:8px"></span>
    <span class="firefly" style="left:470px;top:380px;width:6px;height:6px"></span>
    <span class="firefly" style="left:700px;top:452px;width:7px;height:7px"></span>
    <span class="firefly" style="left:330px;top:690px;width:6px;height:6px"></span>
    <span class="firefly" style="left:80px;top:700px;width:7px;height:7px"></span>
  </div>
  <div class="grain"></div>
</div>

<div class="scene">
  <img class="asset asset-fox only-day" src="../_gen/assets/__FOXDAY__" alt="__SETNAME__ 阿栗（日）">
  <img class="asset asset-fox only-night" src="../_gen/assets/__FOXNIGHT__" alt="__SETNAME__ 阿栗（夜）">
  <img class="asset asset-forest only-day" src="../_gen/assets/__FORESTDAY__" alt="__SETNAME__ 森林（日）">
  <img class="asset asset-forest only-night" src="../_gen/assets/__FORESTNIGHT__" alt="__SETNAME__ 森林（夜）">
  <img class="asset asset-board only-day" src="../_gen/__BOARDDAY__" alt="__SETNAME__ 9×9 棋盘（日）">
  <img class="asset asset-board only-night" src="../_gen/__BOARDNIGHT__" alt="__SETNAME__ 9×9 棋盘（夜）">
  <div class="asset-bunny"><img class="only-day" src="../_gen/assets/__BUNNYDAY__" alt="小团（临时头像）"><img class="only-night" src="../_gen/assets/__BUNNYNIGHT__" alt="小团（临时头像，夜）"></div>
  <span class="tape t1"></span><span class="tape t2"></span>
  <div class="tag"><b>阿栗：</b>__TAGLINE__</div>
  <div class="substamp">__SETNAME__ · 主页 __THEME_LABEL__ · 首轮 mock（非可玩页面）</div>
</div>

<main class="panel">
  <div class="eyebrow"><i></i>ONLINE GAMES · 双人联机 · __EDITION__</div>
  <h1>联机小游戏</h1>
  <p class="tagline">__HEROLINE__</p>
  <p class="hintline">__EDITIONLINE__</p>
  <div class="games">
    <a class="game" href="#gomoku"><span class="gicon"><img class="only-day" src="../_gen/__ICONDAY__" alt="五子棋图标"><img class="only-night" src="../_gen/__ICONNIGHT__" alt="五子棋图标（夜）"></span><span class="gtxt"><b>五子棋</b><span>黑先 · 五连获胜 · 支持悔棋与比分</span></span><span class="go">创建房间 →</span></a>
    <a class="game" href="#llk"><span class="gicon css"><span class="mini">🍄🌼<br>🌰🍃</span></span><span class="gtxt"><b>连连看</b><span>双人各一盘 · 先清空者胜</span></span><span class="go">创建房间 →</span></a>
    <a class="game" href="#monopoly"><span class="gicon css"><span class="mini">🎲🏠</span></span><span class="gtxt"><b>大富翁</b><span>掷骰买地 · 收租盖房 · 破产判负</span></span><span class="go">创建房间 →</span></a>
  </div>
  <p class="joinlabel">或凭房号，来敲敲门</p>
  <div class="joinrow"><span class="field">输入 6 位房号</span><span class="btn">加入房间</span></div>
  <p class="notes"><b>创建房间后，把邀请链接寄给朋友 ✦ 对局就会开始</b><br>跟随本地时间自动切换 日/夜 · 三款游戏 + 房间/邀请/观战/重连/语音（样张为静态设计稿）<br>__CAVEAT__</p>
  <div class="foot">
    <span class="pill"><span class="disc"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span><b>Morning</b> · 点击播放</span>
    <span class="pill">🌿 8 首森林歌单</span><span class="pill">🔔 38 个音效</span>
    <span class="pill ver"><b>__SETNAME__ · __THEME_LABEL__</b></span>
  </div>
  <div class="mockstamp">主页 mockup · __EDITION__ · __THEME_LABEL__ · __DATE__</div>
</main>
<script>
var q=new URLSearchParams(location.search);document.documentElement.dataset.theme=(q.get('theme')==='night'?'night':'day');
</script>
</body>
</html>
'''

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

B = dict(
    TITLE='B 纸艺版', SETNAME='B 纸艺版', EDITION='B 纸艺版 · PAPERCRAFT', THEME_LABEL='日间', DATE='2026-12-19',
    ROOTVARS='''--bg:#F6ECD7;--bg-grad:radial-gradient(1100px 620px at 16% 8%,#FDF4DE,#F4E6C9 58%,#EEDDBD);--ink:#35261C;--muted:#7B6552;--soft:#9A836C;--card:#FFF9EC;--card2:#F7EAD3;--line:#D9BB8E;--line2:#C7A273;--accent:#B93B52;--accent2:#8E2A3D;--forest:#3F7355;--moss2:#BBD79E;--honey:#E2A93B;--tape:#EBA3A8;--tape2:#F6C7BE;--sun:#F8D88C;--shadow:rgba(80,52,28,.25);--panel-shadow:0 14px 30px -18px rgba(80,52,28,.45);--panel:linear-gradient(180deg,#FDF7EA,#FBF2DF);--field:#FFFDF6;--btnink:#FFF8EC;--tile1:#E9D3AC;--tile2:#F5E4C5;--hill1:#E3ECCB;--hill2:#C8DFB1;--hill3:#A8CE96;--hill4:#88B985''',
    NIGHTVARS='''--bg:#1A1735;--bg-grad:radial-gradient(1110px 640px at 15% 8%,#2C2554,#211B3F 58%,#17142E);--ink:#F8EBD2;--muted:#CDBDA6;--soft:#A99A88;--card:#2A2445;--card2:#342D58;--line:#61538D;--line2:#8C7EC2;--accent:#F194A6;--accent2:#E27188;--forest:#8FD3B0;--moss2:#5A8A7C;--honey:#F6C77A;--tape:#C9798F;--tape2:#8E5A86;--sun:#FFE5A8;--shadow:rgba(0,0,0,.5);--panel-shadow:0 18px 34px -18px rgba(0,0,0,.65);--panel:linear-gradient(180deg,#251F44,#1E1A38);--field:#332C57;--btnink:#FFF4EC;--tile1:#4A3F78;--tile2:#372F5D;--hill1:#2D2B59;--hill2:#25264E;--hill3:#1E2044;--hill4:#171A36''',
    FOXDAY='b-fox-day.png', FOXNIGHT='b-fox-night.png', FORESTDAY='b-mushroom_forest-day.png', FORESTNIGHT='b-mushroom_forest-night.png',
    BOARDDAY='b-board-day.png', BOARDNIGHT='b-board-night.png', BUNNYDAY='avatar-b-bunny-day.png', BUNNYNIGHT='avatar-b-bunny-night.png',
    ICONDAY='assets/b-gomoku-icon-day.png', ICONNIGHT='assets/b-gomoku-icon-night.png',
    FOXW='266px', FORESTW='292px', BOARDW='258px', BOARDROT='-1.5deg', BUNNYW='78px', BUNNYL='300px', BUNNYB='418px',
    HEROLINE='剪一段纸森林的午后，邀一位老朋友，下一盘慢慢的小游戏。', TAGLINE='慢慢来，我等你。', HILLS=HILLS_B,
    EDITIONLINE='B 纸艺版 · low-poly papercraft · 奶油纸 / 苔绿 / 罂粟红 / 蜂蜜金',
    CAVEAT='首轮 mock：阿栗=既有 B 纸艺狐；小团=临时纸片兔（正式 B 纸艺兔待渲染）→ 角色一致性待正式化。',
)
C = dict(
    TITLE='粘土版', SETNAME='粘土版', EDITION='粘土版 · HANDMADE CLAY', THEME_LABEL='日间', DATE='2026-12-19',
    ROOTVARS='''--bg:#F7EBD8;--bg-grad:radial-gradient(1100px 640px at 18% 10%,#FDF2DC,#F6E3C8 58%,#EFD8BA);--ink:#3B2A20;--muted:#7F6552;--soft:#A08872;--card:#FFF7E9;--card2:#FAE9D2;--line:#E4C9A4;--line2:#D0AD82;--accent:#C8683F;--accent2:#9E4A2A;--forest:#5C8263;--moss2:#C9DDAF;--honey:#F0B85A;--tape:#F2B58C;--tape2:#F8D2B2;--sun:#FBE0A2;--shadow:rgba(110,64,34,.28);--panel-shadow:0 18px 32px -18px rgba(90,54,28,.5);--panel:linear-gradient(180deg,#FFF8EB,#FCF0DC);--field:#FFFDF7;--btnink:#FFF9EE;--tile1:#F6D7B4;--tile2:#FBE8D0;--hill1:#F3D5B4;--hill2:#EDC49E;--hill3:#E4B58A;--hill4:#D9A57A''',
    NIGHTVARS='''--bg:#1B1840;--bg-grad:radial-gradient(1100px 650px at 18% 10%,#322A60,#241F47 58%,#18152F);--ink:#FBF1DD;--muted:#D1C0AA;--soft:#AD9C8E;--card:#2E2750;--card2:#393060;--line:#655691;--line2:#9080C4;--accent:#F5A27A;--accent2:#E6825C;--forest:#9AD8B6;--moss2:#6C9A8B;--honey:#FFD58A;--tape:#D69AA6;--tape2:#9A6E9C;--sun:#FFE6B2;--shadow:rgba(0,0,0,.55);--panel-shadow:0 20px 36px -18px rgba(0,0,0,.7);--panel:linear-gradient(180deg,#2A244C,#211C3E);--field:#39305F;--btnink:#FFF6EC;--tile1:#4E427B;--tile2:#3A315F;--hill1:#3A3163;--hill2:#2E2A56;--hill3:#24234B;--hill4:#1B1B3C''',
    FOXDAY='clay-fox-day.png', FOXNIGHT='clay-fox-night.png', FORESTDAY='clay-forest-day.png', FORESTNIGHT='clay-forest-night.png',
    BOARDDAY='clay-board-day.png', BOARDNIGHT='clay-board-night.png', BUNNYDAY='avatar-clay-bunny-day.png', BUNNYNIGHT='avatar-clay-bunny-night.png',
    ICONDAY='clay-board-day.png', ICONNIGHT='clay-board-night.png',
    FOXW='268px', FORESTW='286px', BOARDW='248px', BOARDROT='1.5deg', BUNNYW='78px', BUNNYL='300px', BUNNYB='420px',
    HEROLINE='捏一团软陶的午后，邀一位老朋友，下一盘慢慢的小游戏。', TAGLINE='慢慢来，我等你。', HILLS=HILLS_CLAY,
    EDITIONLINE='粘土版 · 手捏黏土 / 毛毡 · 暖橙奶油 / 苔绿 / 蜜金 / 莓红',
    CAVEAT='首轮 mock：阿栗=既有 G0 粘土狐；小团=临时软陶风头像（正式粘土兔 Blender 模型待渲染）→ 角色一致性待正式化。',
)

for name, cfg in (('b-paper', B), ('clay', C)):
    html = TPL
    for k, v in cfg.items():
        html = html.replace('__' + k + '__', v)
    out = ts / name / 'mock' / 'home.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding='utf-8')
    print('wrote', out)


