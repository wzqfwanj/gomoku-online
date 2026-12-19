# -*- coding: utf-8 -*-
"""Generate Monopoly (大富翁) mock pages for B paper / E1 watercolor / clay (day/night).
Ring board 7x7 = 24 spaces; canonical 阿栗/小团 only (阿财 = shop sign/coin, no face -> no new character).
Run: python make_mono_mocks.py
"""
from pathlib import Path
ts = Path(__file__).resolve().parent.parent
VARS = {
    "b-paper": dict(
        day="--ink:#35261C;--muted:#7B6552;--soft:#9A836C;--card:#FFF9EC;--card2:#F7EAD3;--line:#D9BB8E;--line2:#C7A273;--accent:#B93B52;--accent2:#8E2A3D;--forest:#3F7355;--honey:#E2A93B;--field:#FFFDF6;--btnink:#FFF8EC;--bg:#F6ECD7;--hill1:#E3ECCB;--hill2:#C8DFB1;--hill3:#A8CE96;--hill4:#88B985;--tile:#FFFBF1;--tileline:#D9BB8E;",
        night="--ink:#F8EBD2;--muted:#CDBDA6;--soft:#A99A88;--card:#2A2445;--card2:#342D58;--line:#61538D;--line2:#8C7EC2;--accent:#F194A6;--accent2:#E27188;--forest:#8FD3B0;--honey:#F6C77A;--field:#332C57;--btnink:#FFF4EC;--bg:#1A1735;--hill1:#2D2B59;--hill2:#25264E;--hill3:#1E2044;--hill4:#171A36;--tile:#2E2752;--tileline:#61538D;",
        title="B 纸艺版", edition="B PAPERCRAFT",
    ),
    "e1-watercolor": dict(
        day="--ink:#3F3126;--muted:#7D6A57;--soft:#9C8973;--card:#FFF9EE;--card2:#F7ECDA;--line:#DCC7A6;--line2:#C8AE86;--accent:#B4533A;--accent2:#91402B;--forest:#5E7F58;--honey:#E9B45B;--field:#FFFDF8;--btnink:#FFF8EC;--bg:#F7EFDF;--hill1:#E9E0C8;--hill2:#D8DCBE;--hill3:#C6D3AF;--hill4:#B4C59E;--tile:#FFFCF4;--tileline:#DCC7A6;",
        night="--ink:#F8EBD2;--muted:#CDBDA6;--soft:#A99A88;--card:#262040;--card2:#30294F;--line:#5A4C82;--line2:#8C7EC2;--accent:#F194A6;--accent2:#E27188;--forest:#8FD3B0;--honey:#F6C77A;--field:#322B54;--btnink:#FFF4EC;--bg:#16142E;--hill1:#2B2850;--hill2:#232146;--hill3:#1C1A3C;--hill4:#151432;--tile:#2B2449;--tileline:#5A4C82;",
        title="E1 水彩版", edition="E1 WATERCOLOR",
    ),
    "clay": dict(
        day="--ink:#3B2A20;--muted:#7F6552;--soft:#A08872;--card:#FFF7E9;--card2:#FAE9D2;--line:#E4C9A4;--line2:#D0AD82;--accent:#C8683F;--accent2:#9E4A2A;--forest:#5C8263;--honey:#F0B85A;--field:#FFFDF7;--btnink:#FFF9EE;--bg:#F7EBD8;--hill1:#F3D5B4;--hill2:#EDC49E;--hill3:#E4B58A;--hill4:#D9A57A;--tile:#FFF7E9;--tileline:#D9B488;",
        night="--ink:#FBF1DD;--muted:#D1C0AA;--soft:#AD9C8E;--card:#2E2750;--card2:#393060;--line:#655691;--line2:#9080C4;--accent:#F5A27A;--accent2:#E6825C;--forest:#9AD8B6;--honey:#FFD58A;--field:#39305F;--btnink:#FFF6EC;--bg:#1B1840;--hill1:#3A3163;--hill2:#2E2A56;--hill3:#24234B;--hill4:#1B1B3C;--tile:#2E2750;--tileline:#655691;",
        title="粘土版", edition="HANDMADE CLAY",
    ),
}

# ring order: (grid_col, grid_row) 1-based
RING = [(1,1),(2,1),(3,1),(4,1),(5,1),(6,1),(7,1),(7,2),(7,3),(7,4),(7,5),(7,6),(7,7),(6,7),(5,7),(4,7),(3,7),(2,7),(1,7),(1,6),(1,5),(1,4),(1,3),(1,2)]
SPACES = [
    dict(k="corner", n="起点 · 森林入口", ic="🌲", sub="出发得 20", c="#5E7F58"),
    dict(k="prop", n="橡果小屋", ic="🏠", p=60, band="#C68A52"),
    dict(k="prop", n="蘑菇坡", ic="🍄", p=80, band="#C46066"),
    dict(k="prop", n="雏菊田", ic="🌼", p=60, band="#E5B24C"),
    dict(k="prop", n="松果市集", ic="🌰", p=100, band="#9A7048"),
    dict(k="prop", n="蓝莓丛", ic="🫐", p=80, band="#8C78B8"),
    dict(k="corner", n="阿财杂货铺", ic="🪙", sub="铜币 · 道具", c="#B08030"),
    dict(k="prop", n="小溪渡口", ic="⛵", p=100, band="#6F9DB5"),
    dict(k="prop", n="栗子坡", ic="🌰", p=120, band="#B06A4A"),
    dict(k="chance", n="森林奇遇", ic="🍃", sub="抽一张", c="#6C9A72"),
    dict(k="prop", n="蜂蜜铺", ic="🍯", p=140, band="#DEA53E"),
    dict(k="prop", n="萤火林", ic="✨", p=160, band="#7C9E63"),
    dict(k="corner", n="小憩茶亭", ic="🍵", sub="停一回合", c="#8B7355"),
    dict(k="prop", n="月光湖", ic="🌙", p=180, band="#6C7FB0"),
    dict(k="prop", n="树梢屋", ic="🏡", p=200, band="#7A9B6A"),
    dict(k="prop", n="苔藓小筑", ic="🌿", p=100, band="#7E9B6B"),
    dict(k="prop", n="云朵邮局", ic="☁️", p=120, band="#84A9BE"),
    dict(k="prop", n="星星码头", ic="⭐", p=140, band="#D3A34E"),
    dict(k="corner", n="去采蘑菇", ic="🍄", sub="前进 3 格", c="#B46066"),
    dict(k="prop", n="落叶小径", ic="🍂", p=80, band="#C78B4C"),
    dict(k="prop", n="核桃巷", ic="🥜", p=100, band="#A97A55"),
    dict(k="chance", n="阿财的礼物", ic="🎁", sub="随机道具", c="#B08030"),
    dict(k="prop", n="栗子茶屋", ic="🍵", p=120, band="#B48B5B"),
    dict(k="prop", n="橡树王座", ic="👑", p=240, band="#9E7A3C"),
]
TOK_FOX = 2   # 蘑菇坡 (index 2)
TOK_BUN = 3   # 雏菊田 (index 3)
CUR = 2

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
<title>__TITLE__ · 大富翁页样张 · 联机小游戏</title>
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
.bg{position:absolute;inset:0;overflow:hidden;z-index:0;background:var(--bg)}
.bgimg{position:absolute;inset:0;width:1440px;height:900px;object-fit:cover}
.bg .grain{position:absolute;inset:0;background-image:url('../_gen/assets/paper-grain.webp');background-size:420px;opacity:.26;mix-blend-mode:multiply;pointer-events:none}
html[data-theme="night"] .bg .grain{opacity:.13;mix-blend-mode:soft-light}
.hills{position:absolute;left:0;bottom:0;width:1440px;height:900px}
.asset{position:absolute;filter:drop-shadow(0 20px 18px rgba(80,52,28,.25));z-index:3}
.asset-fox{left:28px;bottom:52px;width:236px}
.asset-forest{right:12px;bottom:72px;width:262px}
.tape{position:absolute;width:104px;height:26px;background:repeating-linear-gradient(90deg,#EBA3A8 0 13px,#F6C7BE 13px 26px);opacity:.9;box-shadow:0 3px 6px rgba(60,40,20,.18);transform:rotate(-24deg);z-index:6;border-left:2px dotted rgba(255,255,255,.6);border-right:2px dotted rgba(255,255,255,.6)}
.star{position:absolute;border-radius:50%;background:#FFE5A8;opacity:.85;box-shadow:0 0 8px #FFE5A8}
.firefly{position:absolute;border-radius:50%;background:#FFE08A;box-shadow:0 0 10px 4px rgba(255,224,138,.55),0 0 26px 10px rgba(255,224,138,.22)}
/* HUD */
.hud{position:absolute;left:34px;right:34px;top:16px;height:78px;background:var(--card);border:1.5px solid var(--line);border-radius:20px;box-shadow:0 18px 34px -24px rgba(60,40,20,.55);z-index:30;display:flex;align-items:center;gap:14px;padding:0 18px;background-image:linear-gradient(180deg,rgba(255,255,255,.42),rgba(255,255,255,0) 55%)}
html[data-theme="night"] .hud{background-image:linear-gradient(180deg,rgba(255,255,255,.07),rgba(255,255,255,0) 55%)}
.brand{display:flex;align-items:center;gap:11px;padding-right:14px;border-right:1px dashed var(--line2);height:48px}
.brand .seal{width:40px;height:40px;border-radius:50%;background:var(--honey);color:#3B2A20;display:grid;place-items:center;font-family:'Noto Serif SC',serif;font-size:20px;font-weight:700;box-shadow:inset 0 -2px 0 rgba(0,0,0,.16)}
.brand b{display:block;font-family:'Noto Serif SC',serif;font-size:23px;line-height:1.15;font-weight:700;letter-spacing:.4px}
.brand span{display:block;font-size:9px;letter-spacing:2px;color:var(--soft);margin-top:2px}
.chip{height:38px;border-radius:999px;border:1.5px solid var(--line);background:var(--field);display:inline-flex;align-items:center;gap:7px;padding:0 15px;font-size:13.5px;color:var(--muted);white-space:nowrap}
.chip b{color:var(--ink);font-family:'Noto Serif SC',serif;font-size:15px;letter-spacing:1px}
.chip.ghost{background:var(--card);border-style:dashed}
.score{display:flex;align-items:baseline;gap:8px;font-family:'Noto Serif SC',serif;font-size:22px;font-weight:700;margin-left:2px;white-space:nowrap}
.score i{font-style:normal;font-size:12px;color:var(--soft);font-family:'LXGW WenKai',sans-serif}
.score .dot{width:7px;height:7px;border-radius:50%;background:var(--line2);display:inline-block;margin:0 2px}
.hud .right{margin-left:auto;display:flex;align-items:center;gap:12px}
.timer{font-size:13px;color:var(--muted);letter-spacing:.4px}
.thinking{height:38px;border-radius:999px;background:var(--card2);border:1.5px solid var(--line);padding:0 14px;display:inline-flex;align-items:center;gap:7px;font-size:13px;color:var(--ink);font-weight:700;white-space:nowrap}
.thinking .pulse{width:8px;height:8px;border-radius:50%;background:var(--honey);box-shadow:0 0 0 4px color-mix(in srgb,var(--honey) 28%,transparent)}
/* player cards */
.player{position:absolute;top:106px;width:320px;background:var(--card);border:1.5px solid var(--line);border-radius:20px;padding:11px 14px;z-index:25;display:flex;gap:11px;align-items:center;box-shadow:0 16px 30px -24px rgba(60,40,20,.55);background-image:linear-gradient(180deg,rgba(255,255,255,.38),rgba(255,255,255,0) 60%)}
html[data-theme="night"] .player{background-image:linear-gradient(180deg,rgba(255,255,255,.07),rgba(255,255,255,0) 60%)}
.player.p1{left:34px}.player.p2{right:34px}
.player .ava{width:60px;height:60px;border-radius:50%;overflow:hidden;flex:0 0 60px;border:2px solid var(--line);background:var(--card2)}
.player .ava img{width:100%;height:100%;object-fit:cover;display:block}
.player .pinfo{flex:1;min-width:0}
.player .pname{display:flex;align-items:center;gap:6px;font-family:'Noto Serif SC',serif;font-weight:700;font-size:19px;line-height:1.2;white-space:nowrap}
.player .pname em{font-style:normal;font-size:9.5px;padding:1px 6px;border-radius:999px;background:var(--card2);border:1px solid var(--line);color:var(--muted);font-family:'LXGW WenKai',sans-serif;font-weight:400}
.player .sub{font-size:11.5px;color:var(--muted);margin-top:3px}
.player .coin{font-size:12px;color:var(--ink);margin-top:3px;font-weight:700;white-space:nowrap}
.player .coin span{color:var(--honey);font-family:'Noto Serif SC',serif;font-size:14px}
.player .pts{font-size:10.5px;padding:2px 8px;border-radius:999px;background:var(--accent);color:var(--btnink);align-self:flex-start;font-weight:700;white-space:nowrap}
.player .pts.alt{background:var(--forest)}
/* board */
.mono-panel{position:absolute;left:50%;top:128px;transform:translateX(-50%);width:656px;padding:14px;z-index:20;background:color-mix(in srgb,var(--card) 93%,transparent);border:2px solid var(--line);border-radius:26px;box-shadow:0 28px 50px -30px rgba(50,32,14,.62),0 4px 0 -1px var(--line2);background-image:linear-gradient(180deg,rgba(255,255,255,.45),rgba(255,255,255,0) 38%)}
html[data-theme="night"] .mono-panel{background-image:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0) 38%);box-shadow:0 28px 50px -30px rgba(0,0,0,.75),0 4px 0 -1px var(--line2)}
.mono-grid{display:grid;grid-template-columns:repeat(7,1fr);grid-template-rows:repeat(7,1fr);gap:5px;width:628px;height:628px}
.sq{position:relative;background:var(--tile);border:1.5px solid var(--tileline);border-radius:10px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:0;overflow:hidden;box-shadow:0 2px 0 -1px color-mix(in srgb,var(--tileline) 55%,transparent)}
.sq .band{position:absolute;top:0;left:0;right:0;height:8px;background:var(--band)}
.sq .ic{font-size:21px;line-height:1;margin-top:4px}
.sq .nm{font-family:'Noto Serif SC',serif;font-weight:700;font-size:10px;line-height:1.2;margin-top:2px;white-space:nowrap}
.sq .pr{font-size:8px;color:var(--muted);line-height:1.2;margin-top:1px}
.sq.corner{background:var(--card2)}
.sq.corner .ic{font-size:24px;margin-top:2px}
.sq.corner .nm{font-size:9px;margin-top:1px}
.sq.corner .pr{font-size:7.5px}
.sq.chance{background:linear-gradient(160deg,var(--card2),var(--card))}
.sq.cur{outline:2.5px solid var(--accent);outline-offset:-2px;box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 22%,transparent),0 6px 14px -8px rgba(70,44,20,.5);z-index:3}
.tok{position:absolute;bottom:3px;left:3px;width:23px;height:23px;border-radius:50%;border:2px solid var(--card);overflow:hidden;box-shadow:0 2px 5px rgba(0,0,0,.35);z-index:4;background:var(--card2)}
.tok img{width:100%;height:100%;object-fit:cover;display:block}
.tok.p2{left:auto;right:3px}
/* center */
.mono-center{grid-column:2/7;grid-row:2/7;position:relative;z-index:2;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;background:radial-gradient(ellipse at 50% 32%,color-mix(in srgb,var(--card2) 88%,var(--honey) 12%),var(--card2));border:2px dashed var(--line2);border-radius:20px;margin:1px;padding:10px 14px;overflow:hidden}
.mono-center::before{content:"";position:absolute;inset:0;background-image:url('../_gen/assets/paper-grain.webp');background-size:300px;opacity:.3;mix-blend-mode:multiply;pointer-events:none}
.mc-kicker{font-family:'Noto Serif SC',serif;font-size:9.5px;letter-spacing:2.6px;color:var(--accent);font-weight:600;z-index:1}
.mc-title{font-family:'Noto Serif SC',serif;font-weight:700;font-size:46px;line-height:1.12;letter-spacing:2px;margin:2px 0 2px;z-index:1}
.mc-sub{font-size:11.5px;color:var(--muted);z-index:1}
.mc-sub b{color:var(--accent);font-family:'Noto Serif SC',serif}
.dice-row{display:flex;align-items:center;gap:9px;margin:10px 0 7px;z-index:1}
.die{width:42px;height:42px;border-radius:11px;background:var(--tile);border:2px solid var(--line2);box-shadow:0 4px 0 -1px var(--line),0 8px 10px -6px rgba(50,32,14,.4);display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(3,1fr);padding:6px;gap:1px}
.die i{width:6px;height:6px;border-radius:50%;background:var(--ink);display:block;align-self:center;justify-self:center}
.dice-total{font-family:'Noto Serif SC',serif;font-size:15px;font-weight:700;color:var(--accent);margin-left:2px}
.mc-msg{z-index:1;background:color-mix(in srgb,var(--tile) 82%,transparent);border:1px solid var(--line);border-radius:12px;padding:6px 11px;font-size:11px;color:var(--ink);line-height:1.55;max-width:330px}
.mc-msg b{color:var(--accent);font-family:'Noto Serif SC',serif}
.mc-actions{display:flex;gap:9px;margin-top:10px;z-index:1}
.mc-btn{height:38px;padding:0 17px;border-radius:12px;border:2px solid var(--accent2);background:var(--accent);color:var(--btnink);font-family:'Noto Serif SC',serif;font-weight:700;font-size:14px;display:inline-flex;align-items:center;gap:5px;box-shadow:0 4px 0 -1px var(--accent2),0 8px 14px -8px rgba(60,40,20,.45);white-space:nowrap}
.mc-btn.plain{background:var(--tile);color:var(--ink);border-color:var(--line);box-shadow:0 3px 0 -1px var(--line2)}
.mc-foot{font-size:9.5px;color:var(--soft);margin-top:7px;z-index:1;letter-spacing:.3px}
/* bottom */
.chip-bottom{position:absolute;bottom:14px;z-index:28;height:44px;border-radius:999px;background:var(--card);border:1.5px solid var(--line);padding:0 15px;display:inline-flex;align-items:center;gap:8px;font-size:13px;color:var(--muted);box-shadow:0 12px 22px -18px rgba(60,40,20,.55)}
.chip-bottom.left{left:34px}.chip-bottom.right{right:34px}
.chip-bottom .disc{width:28px;height:28px;border-radius:50%;background:var(--forest);display:grid;place-items:center;color:#FFF8EC;flex:0 0 28px}
.chip-bottom .disc svg{width:11px;height:11px}
.chip-bottom b{color:var(--ink);font-family:'Noto Serif SC',serif;font-size:13px}
.chip-bottom .bars{display:inline-flex;align-items:flex-end;gap:2px;height:13px}.chip-bottom .bars i{width:3px;background:var(--honey);border-radius:1px;display:block}
.badgechar{position:absolute;left:50%;top:110px;transform:translateX(-50%);z-index:29;font-size:11px;color:var(--muted);background:color-mix(in srgb,var(--card) 88%,transparent);border:1px solid var(--line);border-radius:999px;padding:3px 12px;letter-spacing:.3px;white-space:nowrap}
.stamp{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);font-size:10px;color:var(--soft);letter-spacing:.5px;z-index:20;white-space:nowrap;text-align:center}
/* set variants */
body.set-b-paper .mono-panel{border-radius:22px}
body.set-clay .mono-panel{border-radius:30px;border-width:2.5px}
body.set-clay .sq{border-radius:14px;box-shadow:inset 0 2px 0 rgba(255,255,255,.6),0 3px 0 -1px color-mix(in srgb,var(--tileline) 60%,transparent)}
body.set-watercolor .mono-panel{border-radius:18px}
/* E1: keep canonical faces visible above board -> lower + smaller */
.set-e1-watercolor .mono-panel{top:352px;width:524px;padding:10px}
.set-e1-watercolor .mono-grid{width:500px;height:500px;gap:4px}
.set-e1-watercolor .mc-title{font-size:34px}
.set-e1-watercolor .mc-kicker{font-size:8.5px}
.set-e1-watercolor .mc-sub{font-size:10px}
.set-e1-watercolor .dice-row{margin:5px 0 4px;gap:7px}
.set-e1-watercolor .die{width:32px;height:32px;border-radius:8px;padding:4px}
.set-e1-watercolor .die i{width:5px;height:5px}
.set-e1-watercolor .dice-total{font-size:13px}
.set-e1-watercolor .mc-msg{font-size:9.5px;padding:4px 9px;max-width:300px}
.set-e1-watercolor .mc-actions{margin-top:6px}
.set-e1-watercolor .mc-btn{height:32px;font-size:12.5px;padding:0 13px}
.set-e1-watercolor .mc-foot{font-size:8.5px;margin-top:4px}
.set-e1-watercolor .sq .ic{font-size:17px}
.set-e1-watercolor .sq .nm{font-size:8px}
.set-e1-watercolor .sq .pr{font-size:6.5px}
.set-e1-watercolor .sq.corner .ic{font-size:19px}
.set-e1-watercolor .sq.corner .nm{font-size:7px}
.set-e1-watercolor .tok{width:19px;height:19px;bottom:2px;left:2px}
.set-e1-watercolor .tok.p2{left:auto;right:2px}
.set-e1-watercolor .badgechar{top:102px;font-size:10px;padding:2px 10px}
.set-e1-watercolor .stamp{display:none}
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
__SCENE__

<div class="hud">
  <div class="brand"><span class="seal">富</span><div><b>联机小游戏 · 大富翁</b><span>FOREST MONOPOLY · __EDITION__</span></div></div>
  <span class="chip">房间 <b>MON3P7K</b></span>
  <span class="chip ghost">⧉ 复制邀请链接</span>
  <div class="score"><span>阿栗</span><span>320</span><span class="dot"></span><span>280</span><span>小团</span><i>金币 · 第 6 回合</i></div>
  <div class="right"><span class="timer">计时 08:12</span><span class="thinking"><span class="pulse"></span>轮到阿栗 · 掷骰子 00:04</span></div>
</div>

<div class="player p1"><div class="ava"><img class="only-day" src="__AVA_FOX_DAY__" alt="阿栗"><img class="only-night" src="__AVA_FOX_NIGHT__" alt="阿栗（夜）"></div><div class="pinfo"><div class="pname">阿栗 <em>先手 · 你</em></div><div class="sub">本地玩家 · 小房东</div><div class="coin"><span>320</span> 金币 · 3 地产 · 1 小屋</div></div><span class="pts">领先 40</span></div>
<div class="player p2"><div class="ava"><img class="only-day" src="__AVA_BUN_DAY__" alt="小团"><img class="only-night" src="__AVA_BUN_NIGHT__" alt="小团（夜）"></div><div class="pinfo"><div class="pname">小团 <em>后手 · 在线</em></div><div class="sub">同桌好友 · 在线</div><div class="coin"><span>280</span> 金币 · 2 地产 · 1 小屋</div></div><span class="pts alt">紧随其后</span></div>

<div class="mono-panel">
  <div class="mono-grid">
    __SPACES__
    <div class="mono-center">
      <div class="mc-kicker">FOREST MONOPOLY · 双人桌游</div>
      <div class="mc-title">森林大富翁</div>
      <div class="mc-sub"><b>阿财杂货铺</b> · 第 6 回合 · 日/夜</div>
      <div class="dice-row">
        <span class="die"><i></i><i></i><i></i><i></i><i></i></span>
        <span class="die"><i></i><i></i><i></i></span>
        <span class="dice-total">掷出 8 点！</span>
      </div>
      <div class="mc-msg"><b>阿栗</b> 掷出 8 点，落在「<b>蘑菇坡</b>」——花 80 金币买下小屋，<b>小团</b> 路过留下 16 金币茶钱 ☕</div>
      <div class="mc-actions"><span class="mc-btn">🎲 掷骰子</span><span class="mc-btn plain">买下 · 80</span></div>
      <div class="mc-foot">阿财杂货铺：路过可买道具（不出镜）· 掷骰 / 买地 / 收租 / 盖房 / 破产判负</div>
    </div>
  </div>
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
    if setn == 'e1-watercolor':
        bg = '<img class="bgimg only-day" src="../_gen/mono-bg-day.png" alt="E1 大富翁背景（日）"><img class="bgimg only-night" src="../_gen/mono-bg-night.png" alt="E1 大富翁背景（夜）">'
        scene = ''
        ava_fox = ['../../_character-sheet/watercolor/avatar-fox-day.png', '../../_character-sheet/watercolor/avatar-fox-night.png']
        ava_bun = ['../../_character-sheet/watercolor/avatar-tuantuan-day.png', '../../_character-sheet/watercolor/avatar-tuantuan-night.png']
        tok_fox = ['../../_character-sheet/watercolor/avatar-fox-day.png', '../../_character-sheet/watercolor/avatar-fox-night.png']
        tok_bun = ['../../_character-sheet/watercolor/avatar-tuantuan-day.png', '../../_character-sheet/watercolor/avatar-tuantuan-night.png']
    else:
        base = 'b-paper' if setn == 'b-paper' else 'clay'
        fox = 'b-fox' if base == 'b-paper' else 'clay-fox'
        forest = 'b-mushroom_forest' if base == 'b-paper' else 'clay-forest'
        hills = HILLS_B if base == 'b-paper' else HILLS_CLAY
        tape = '<span class="tape" style="left:290px;top:230px;width:96px;transform:rotate(-24deg)"></span><span class="tape" style="left:180px;bottom:240px;width:82px;transform:rotate(22deg);background:repeating-linear-gradient(90deg,#3F7355 0 12px,#3F7355 12px 24px)"></span>' if base == 'b-paper' else ''
        bg = f'{hills}<span style="position:absolute;left:596px;top:74px;width:110px;height:110px;border-radius:50%;background:var(--honey);opacity:.28;box-shadow:0 0 60px var(--honey)"></span>'
        scene = f'''<img class="asset asset-fox only-day" src="../_gen/assets/{fox}-day.png" alt="阿栗（日）"><img class="asset asset-fox only-night" src="../_gen/assets/{fox}-night.png" alt="阿栗（夜）">
<img class="asset asset-forest only-day" src="../_gen/assets/{forest}-day.png" alt="森林（日）"><img class="asset asset-forest only-night" src="../_gen/assets/{forest}-night.png" alt="森林（夜）">
{tape}'''
        ava_fox = [f'../_gen/assets/avatar-b-fox-day.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-fox-day.png', f'../_gen/assets/avatar-b-fox-night.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-fox-night.png']
        ava_bun = [f'../_gen/assets/avatar-b-bunny-day.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-bunny-day.png', f'../_gen/assets/avatar-b-bunny-night.png' if base == 'b-paper' else '../_gen/assets/avatar-clay-bunny-night.png']
        tok_fox, tok_bun = ava_fox, ava_bun
    tiles = []
    for i, sp in enumerate(SPACES):
        col, row = RING[i]
        cls = 'sq ' + sp['k'] + (' cur' if i == CUR else '')
        style = f'grid-column:{col};grid-row:{row};'
        if sp.get('band'):
            style += f'--band:{sp["band"]};'
        inner = ''
        if sp['k'] == 'prop':
            inner = f'<span class="band"></span><span class="ic">{sp["ic"]}</span><span class="nm">{sp["n"]}</span><span class="pr">{sp["p"]} 金币</span>'
        else:
            inner = f'<span class="ic">{sp["ic"]}</span><span class="nm">{sp["n"]}</span><span class="pr">{sp.get("sub","")}</span>'
        if i == TOK_FOX:
            inner += f'<span class="tok p1"><img class="only-day" src="{tok_fox[0]}" alt="阿栗"><img class="only-night" src="{tok_fox[1]}" alt="阿栗（夜）"></span>'
        if i == TOK_BUN:
            inner += f'<span class="tok p2"><img class="only-day" src="{tok_bun[0]}" alt="小团"><img class="only-night" src="{tok_bun[1]}" alt="小团（夜）"></span>'
        tiles.append(f'<div class="{cls}" style="{style}">{inner}</div>')
    tiles_html = '\n    '.join(tiles)
    if setn == 'e1-watercolor':
        stamp = ''
    elif setn == 'b-paper':
        stamp = 'B 纸艺版 · 大富翁页 · 首轮 mock（阿栗=既有 B 纸艺狐；小团=临时纸片兔；阿财仅店招不出脸；非可玩页面）'
    else:
        stamp = '粘土版 · 大富翁页 · 首轮 mock（阿栗=G0 粘土狐；小团=临时软陶风兔头像；阿财仅店招不出脸；非可玩页面）'
    h = BASE.replace('__TITLE__', cfg['title']).replace('__VARS_DAY__', cfg['day']).replace('__VARS_NIGHT__', cfg['night']) \
        .replace('__BG__', bg).replace('__SCENE__', scene).replace('__EDITION__', cfg['edition']).replace('__SETID__', setn) \
        .replace('__AVA_FOX_DAY__', ava_fox[0]).replace('__AVA_FOX_NIGHT__', ava_fox[1]) \
        .replace('__AVA_BUN_DAY__', ava_bun[0]).replace('__AVA_BUN_NIGHT__', ava_bun[1]) \
        .replace('__SPACES__', tiles_html).replace('__STAMP__', stamp)
    out = ts / setn / 'mock' / 'monopoly.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(h, encoding='utf-8')
    return out

if __name__ == '__main__':
    for s in VARS:
        print('wrote', build_html(s))
