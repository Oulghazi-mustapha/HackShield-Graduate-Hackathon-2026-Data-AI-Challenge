"""HTML / CSS / JS of the static review portal (see vericlaim/portal.py for the data).

Self-contained: no CDN, no font file. The type families are named first in the font stacks and fall
back to system fonts when they are not installed. All shapes are 2D SVG drawn here.
"""
from __future__ import annotations

CSS = r"""
:root{--bg:#08090C;--s1:#15181F;--s2:#1C1F27;--s3:#262A33;--line:#262B35;--line2:#2F3541;--line3:#3D4350;
--ink:#EDEAE3;--ink2:#D6D2CA;--ink3:#B9B6AE;--muted:#8C8F9A;--faint:#6E717B;
--lime:#C6F432;--on-lime:#0A0C05;--orange:#FF6A2B;--violet:#B9A6FF;--red:#FF3B3B;--paper:#EDEAE3;
--display:"Unbounded","Segoe UI Black","Arial Black",system-ui,sans-serif;
--body:"Inter","Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif;
--mono:"JetBrains Mono","Cascadia Mono",Consolas,ui-monospace,monospace}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 var(--body)}
body{background-image:radial-gradient(rgba(255,255,255,.035) 1px,transparent 1px);background-size:22px 22px}
a{color:inherit}button{font:inherit;color:inherit}
.mono{font-family:var(--mono)}.lime{color:var(--lime)}.orange{color:var(--orange)}.violet{color:var(--violet)}.muted{color:var(--muted)}
.kicker{font-family:var(--mono);font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
/* top bar */
.top{position:sticky;top:0;z-index:10;display:flex;align-items:center;gap:20px;padding:14px 28px;
background:rgba(8,9,12,.85);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none}
.brand b{font-family:var(--display);font-weight:800;letter-spacing:.02em;font-size:16px}
.appfoot{text-align:center;padding:18px 16px 26px;font-family:var(--mono);font-size:11px;letter-spacing:.06em;color:var(--ink3);border-top:1px solid var(--line)}
.claimbar .back{padding:6px 12px;font-size:12.5px}
.nav{margin:0 auto;display:flex;gap:4px;background:var(--s1);border:1px solid var(--line);border-radius:99px;padding:5px}
.nav button{border:0;background:transparent;padding:8px 16px;border-radius:99px;cursor:pointer;font-size:13px;font-weight:500;color:var(--ink2)}
.nav button.on{background:var(--lime);color:var(--on-lime);font-weight:700}
.nav button .cnt{color:var(--orange);font-weight:700;margin-left:4px}.nav button.on .cnt{color:var(--on-lime)}
.live{font-family:var(--mono);font-size:11px;letter-spacing:.08em;color:var(--lime);display:flex;align-items:center;gap:8px;white-space:nowrap}
.live:before{content:"";width:7px;height:7px;border-radius:50%;background:var(--lime);box-shadow:0 0 8px var(--lime)}
main{max-width:1320px;margin:0 auto;padding:34px 28px 80px}
/* type */
.h-hero{font-family:var(--display);font-weight:800;font-size:clamp(38px,5.6vw,72px);line-height:1.02;letter-spacing:-.02em;margin:10px 0 18px}
.h-xl{font-family:var(--display);font-weight:800;font-size:clamp(32px,4.4vw,58px);letter-spacing:-.01em;margin:6px 0 14px;line-height:1.05}
.h-sec{font-family:var(--display);font-weight:700;font-size:22px;margin:0}
.lead{color:var(--ink3);font-size:16px;max-width:560px}
/* cards, pills, badges */
.card{background:var(--s1);border:1px solid var(--line);border-radius:20px;padding:22px}
.card.tight{padding:16px}.card h3{font-family:var(--display);font-weight:700;font-size:18px;margin:0 0 14px}
.corner{position:relative}.corner:before,.corner:after{content:"";position:absolute;width:14px;height:14px;border:2px solid var(--lime)}
.corner:before{left:-8px;top:-8px;border-right:0;border-bottom:0}.corner:after{right:-8px;bottom:-8px;border-left:0;border-top:0}
.btn{display:inline-flex;align-items:center;gap:8px;border-radius:99px;padding:12px 20px;font-weight:600;cursor:pointer;border:1px solid var(--line3);background:transparent}
.btn.primary{background:var(--lime);color:var(--on-lime);border-color:var(--lime)}
.pill{border:1px solid var(--line3);background:transparent;border-radius:99px;padding:6px 14px;font-size:13px;cursor:pointer;color:var(--ink2)}
.pill.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.badge{display:inline-flex;align-items:center;gap:6px;font-family:var(--mono);font-size:11px;letter-spacing:.06em;text-transform:uppercase;
padding:3px 9px;border-radius:99px;border:1px solid var(--line3);color:var(--ink3);white-space:nowrap}
.b-lime{color:var(--lime);border-color:rgba(198,244,50,.45);background:rgba(198,244,50,.07)}
.b-orange{color:var(--orange);border-color:rgba(255,106,43,.5);background:rgba(255,106,43,.08)}
.b-violet{color:var(--violet);border-color:rgba(185,166,255,.5);background:rgba(185,166,255,.08)}
.b-red{color:var(--red);border-color:rgba(255,59,59,.55);background:rgba(255,59,59,.08)}
.stamp{display:inline-block;font-family:var(--display);font-weight:800;text-transform:uppercase;letter-spacing:.04em;font-size:13px;
padding:6px 12px;border:2px solid currentColor;transform:rotate(-4deg)}
.stamp.big{font-size:26px;padding:10px 20px;border-width:3px}
.stamp small{display:block;font-family:var(--mono);font-size:10px;letter-spacing:.08em;font-weight:500;margin-top:2px}
.cite{font-family:var(--mono);font-size:11.5px;border:1px solid rgba(198,244,50,.45);color:var(--lime);background:rgba(198,244,50,.06);
border-radius:6px;padding:1px 7px;margin:2px 2px;cursor:pointer}
.cite:hover,.cite.on{background:var(--lime);color:var(--on-lime)}
.cite.bad{border-color:var(--red);color:var(--red);background:transparent}
.grid{display:grid;gap:20px}.g2{grid-template-columns:1fr 1fr}.g-hero{grid-template-columns:1.25fr .9fr;align-items:center}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.sp{flex:1}
.hl{outline:2px solid var(--lime)!important;outline-offset:2px;background:rgba(198,244,50,.07)!important}
.notice{font-size:12.5px;color:var(--muted);margin:10px 0 0}
/* home */
.donut-legend div{display:flex;align-items:center;gap:10px;margin:6px 0}.donut-legend i{width:10px;height:10px;display:inline-block}
.stat2{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--line);border-radius:14px;margin-top:18px}
.stat2>div{padding:12px 16px}.stat2>div+div{border-left:1px solid var(--line)}
.stat2 b{font-family:var(--display);font-size:22px;display:block}
.ticker{font-family:var(--mono);font-size:12.5px;color:var(--muted);border-top:1px solid var(--line);border-bottom:1px solid var(--line);
padding:12px 0;margin:30px 0;display:flex;flex-wrap:wrap;gap:8px 30px}
.ticker b{font-weight:500}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}
.ccard{background:var(--s1);border:1px solid var(--line);border-radius:14px;padding:18px;cursor:pointer;display:flex;flex-direction:column;gap:8px;min-height:190px}
.ccard:hover{border-color:var(--line3)}.ccard.fraud{border-color:rgba(255,106,43,.6);background:linear-gradient(180deg,rgba(255,106,43,.08),var(--s1) 60%)}
.ccard .amt{font-family:var(--display);font-weight:800;font-size:28px}
.ccard .foot{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;gap:8px}
.chain{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;position:relative;margin-top:22px}
.chain:before{content:"";position:absolute;left:6%;right:6%;top:24px;border-top:1px solid rgba(198,244,50,.5)}
.chain>div{text-align:center;position:relative}
.chain .dot{width:48px;height:48px;border-radius:50%;margin:0 auto 10px;display:flex;align-items:center;justify-content:center;
font-family:var(--mono);font-size:12px;background:var(--bg);border:1.5px solid var(--lime);color:var(--lime)}
.chain .dot.es{background:var(--lime);color:var(--on-lime);font-weight:700}
.chain .dot.o{border-color:var(--orange);color:var(--orange)}.chain .dot.v{border-color:var(--violet);color:var(--violet)}
.chain b{display:block;font-size:13px}.chain span{font-size:11.5px;color:var(--muted)}
/* claim */
.crumb{font-family:var(--mono);font-size:11.5px;letter-spacing:.1em;color:var(--muted);text-transform:uppercase}
.crumb a{cursor:pointer;text-decoration:none}.crumb a:hover{color:var(--lime)}
.facts{display:inline-grid;grid-auto-flow:column;border:1px solid var(--line);border-radius:4px}
.facts>div{padding:10px 16px}.facts>div+div{border-left:1px solid var(--line)}
.facts .l{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--muted);text-transform:uppercase}
.facts .v{font-weight:600;font-size:15px}
.subtabs{display:flex;gap:6px;margin:22px 0}
.claimbar{position:sticky;top:var(--hdr,64px);z-index:5;display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:-8px 0 18px;padding:10px 0;background:var(--bg);border-bottom:1px solid var(--line)}
.claimbar .subtabs{margin:0}.claimbar .crumb{font-size:12px}.claimbar .crumb [aria-current]{color:var(--ink)}
.noclaim{max-width:820px;margin:40px auto;padding:32px}
.qtiles{margin:10px 0 6px}.qtiles .v{font-size:26px}.qtiles .s{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.morefilters>summary{list-style:none;display:inline-flex;align-items:center;gap:8px;cursor:pointer;font-size:12.5px;color:var(--ink2);padding:6px 0;margin:2px 0}
.morefilters>summary::-webkit-details-marker{display:none}.morefilters>summary::before{content:"▸";color:var(--muted);font-size:11px}.morefilters[open]>summary::before{content:"▾"}
.queue-note{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:8px 0 2px;font-size:13px;color:var(--ink2)}
.decide{display:flex;flex-direction:column;align-items:flex-end;gap:10px;margin-top:22px;max-width:360px;text-align:right}
.decide .exp{justify-content:flex-end}
#print-sheet{display:none}
@media print{
  html.ps body{background:#fff!important;color:#111}
  html.ps body>*:not(#print-sheet){display:none!important}
  html.ps #print-sheet{display:block;font:9pt/1.35 Arial,Helvetica,sans-serif;color:#111}
  #print-sheet h1{font:700 15pt Arial,sans-serif;margin:0 0 2px}#print-sheet h2{font:700 10pt Arial,sans-serif;color:#1d3557;margin:8px 0 3px}
  #print-sheet .sub{color:#444;margin:0 0 4px}#print-sheet .warn{font-weight:700;margin:0 0 4px}
  #print-sheet table{width:100%;border-collapse:collapse}#print-sheet th,#print-sheet td{border:.5pt solid #b8c4d0;padding:2px 4px;text-align:left;vertical-align:top}
  #print-sheet th{background:#eef2f6;width:22%;font-weight:600;text-transform:none;letter-spacing:0;font-family:Arial,sans-serif;font-size:9pt;color:#111}#print-sheet .cit th{width:auto}#print-sheet .m{font-family:'Courier New',monospace;font-size:8pt;word-break:break-all}
  @page{size:A4;margin:12mm}
}
.info{display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:50%;border:1px solid var(--line2);
  font:600 10.5px/1 var(--mono);color:var(--muted);cursor:help;position:relative;vertical-align:middle;margin-left:4px;text-transform:none;letter-spacing:0}
.info:hover,.info:focus{color:var(--lime);border-color:var(--lime);outline:none}
.info:hover::after,.info:focus::after{content:attr(data-tip);position:absolute;z-index:30;top:calc(100% + 8px);left:50%;transform:translateX(-50%);
  width:max-content;max-width:min(340px,80vw);white-space:normal;background:var(--s2);color:var(--ink);border:1px solid var(--line2);border-radius:10px;
  padding:10px 12px;font:400 12.5px/1.45 var(--body);text-align:left;box-shadow:0 8px 24px rgba(0,0,0,.45)}
.folds{display:flex;flex-direction:column;gap:12px;margin-top:20px}
.fold{padding:0}.fold>summary{list-style:none;cursor:pointer;display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;padding:16px 22px}
.fold>summary::-webkit-details-marker{display:none}
.fold>summary::before{content:"▸";color:var(--muted);font-size:12px;transition:transform .15s}.fold[open]>summary::before{transform:rotate(90deg)}
.fold .ft{font-family:var(--display);font-weight:700;font-size:16px}.fold .fs{font-size:12.5px;color:var(--muted)}
.fold>summary:hover .ft,.fold>summary:focus-visible .ft{color:var(--lime)}.fold .fb{padding:0 22px 20px}
.core{margin-top:4px;margin-bottom:20px}.frisk{display:flex;gap:16px;align-items:center;flex-wrap:wrap}.frisk .gwrap{flex:none}.frisk .gwrap svg{width:180px;height:auto}
.frisk .sigs{flex:1 1 220px;min-width:0}.frisk .sig{grid-template-columns:minmax(0,1fr) minmax(40px,90px) 44px}.frisk .sig>span:first-child{overflow-wrap:anywhere}
.fold>summary{color:var(--ink);font-size:inherit}.fold .ft{color:var(--ink)}
.mini{font-size:11.5px;color:var(--muted)}
.appfoot div+div{margin-top:4px}
.todo ol{margin:0;padding-left:22px}.todo li{margin:0 0 12px;font-size:14px}.todo li::marker{color:var(--violet);font-family:var(--mono)}
.todo .cites{margin-top:4px;display:flex;flex-wrap:wrap;gap:4px}
.dupban{border:1px solid var(--orange);background:rgba(255,106,43,.07);border-radius:14px;padding:14px 18px;margin:0 0 20px}
.dupban ul{margin:8px 0 0;padding-left:18px}.dupban li{margin:4px 0;font-size:13.5px}.dupban a{color:var(--lime)}
.graph{position:relative;display:grid;grid-template-columns:1.15fr 1fr 1fr .8fr;gap:28px;align-items:start}
.graph svg.edges{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}
.gcol h4{font-family:var(--mono);font-size:11px;letter-spacing:.1em;color:var(--muted);font-weight:500;margin:0 0 10px;text-transform:uppercase}
.gnode{border:1px solid var(--line2);background:var(--s2);border-radius:4px;padding:8px 10px;margin-bottom:10px;position:relative;z-index:1;cursor:pointer}
.gnode .id{font-family:var(--mono);font-size:11px;color:var(--lime)}.gnode .t{font-size:12.5px;color:var(--ink2)}
.gnode.issue{border-color:rgba(255,106,43,.6);background:rgba(255,106,43,.06)}.gnode.issue .id{color:var(--orange)}
.gnode.clause .id{font-family:var(--display);font-size:15px;color:var(--ink);font-weight:700}
.gnode.clause.dim{opacity:.45}.gnode.dec{border-color:var(--lime);background:rgba(198,244,50,.08)}
.gnode.dec.fraud{border-color:var(--orange);background:var(--orange);color:#120700}.gnode.dec.fraud .t{color:#200b02}
.gnode.dec.human{border-color:var(--violet);background:rgba(185,166,255,.12)}
.gnode.dec b{font-family:var(--display);font-size:18px;display:block}
.gauge text{font-family:var(--display)}
.sig{display:grid;grid-template-columns:1fr 150px 54px;gap:10px;align-items:center;padding:6px 0;cursor:pointer}
.sig .bar{height:8px;background:var(--s3);border-radius:2px;overflow:hidden}.sig .bar i{display:block;height:100%;background:var(--orange)}
.sig .v{font-family:var(--mono);font-size:12px;text-align:right}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--muted);font-weight:500;text-transform:uppercase}
td.mono{font-size:12px}.attrs{font-family:var(--mono);font-size:11px;color:var(--muted);word-break:break-word}
.clause{border:1px solid var(--line2);border-radius:10px;padding:10px 12px;margin-bottom:8px}
.steps{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.steps .s{border:1px solid var(--line2);border-radius:99px;padding:5px 12px;font-size:12.5px}
.cf li{margin:4px 0}
details summary{cursor:pointer;color:var(--lime);font-size:13px}
pre{white-space:pre-wrap;font-family:var(--mono);font-size:12px;margin:10px 0 0;color:var(--ink2)}
.letter{background:var(--s2);border-radius:12px;padding:16px;font-size:13.5px;color:var(--ink2)}
/* damage */
.dmg{display:grid;grid-template-columns:270px 1fr 300px;gap:20px;align-items:start}
.chips{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:18px 0 20px}
.chip{background:var(--s1);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.chip b{font-family:var(--display);font-weight:800;font-size:24px;display:block}.chip span{font-size:12.5px;color:var(--muted)}
.chip.lime{background:var(--lime);color:var(--on-lime);border-color:var(--lime)}.chip.lime span{color:#2d3a00}
.chip.orange b{color:var(--orange)}
.unobs{margin-top:12px;border-top:1px solid var(--line);padding-top:8px}.unobs summary{cursor:pointer;font-size:12.5px;color:var(--ink2);padding:6px 4px}
.parts .grp{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--muted);margin:12px 0 6px;text-transform:uppercase}
.part{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;cursor:pointer;font-size:13px}
.part:hover{background:var(--s2)}.part.sel{background:var(--s3);box-shadow:inset 3px 0 0 var(--lime)}
.part .dot{width:9px;height:9px;border-radius:50%;flex:none}.part .st{margin-left:auto;font-family:var(--mono);font-size:10px;letter-spacing:.06em}
.st-endommage{color:var(--orange)}.st-contradiction{color:var(--red)}.st-devis_seul{color:var(--violet)}.st-intact{color:var(--lime)}.st-non_observe{color:var(--muted)}
.d-endommage{background:var(--orange)}.d-contradiction{background:var(--red)}.d-devis_seul{background:var(--violet)}.d-intact{background:var(--lime)}.d-non_observe{background:var(--line3)}
.schema{background:var(--s1);border:1px solid var(--line);border-radius:20px;padding:16px}
.schema svg{width:100%;height:auto;display:block}
.pz{cursor:pointer;transition:fill .15s,stroke-width .15s;stroke-width:1.5}
.pz:hover{stroke-width:3}.pz.sel{stroke:#fff!important;stroke-width:3.5}
.pz.endommage{fill:rgba(255,106,43,.55);stroke:var(--orange)}.pz.endommage.sev-minor{fill:rgba(255,106,43,.32)}.pz.endommage.sev-severe{fill:rgba(255,106,43,.85)}
.pz.contradiction{fill:rgba(255,59,59,.22);stroke:var(--red);stroke-dasharray:6 4}
.pz.devis_seul{fill:rgba(185,166,255,.16);stroke:var(--violet);stroke-dasharray:6 4}
.pz.intact{fill:rgba(198,244,50,.07);stroke:rgba(198,244,50,.65)}
.pz.non_observe{fill:#1C1F27;stroke:#3A3F4B}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--muted);margin-top:10px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.detail{display:grid;grid-template-columns:1.3fr 1fr;gap:20px;margin-top:20px}
.detail h2{font-family:var(--display);font-weight:800;font-size:26px;margin:4px 0 10px}
.mbox{border:1px solid var(--line2);border-radius:10px;padding:10px 12px}
.mbox .l{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--muted);text-transform:uppercase}
.mbox .v{font-family:var(--display);font-weight:700;font-size:16px;line-height:1.25;white-space:nowrap;overflow-wrap:normal;word-break:keep-all}
.mgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(132px,1fr));gap:10px}
.cbar{height:5px;background:var(--s3);border-radius:3px;margin-top:6px;overflow:hidden}.cbar i{display:block;height:100%;background:var(--orange)}
.evtext{font-size:12.5px;color:var(--ink3);border-left:2px solid var(--lime);padding:4px 10px;margin:6px 0}
.photo{display:flex;gap:10px;align-items:center;padding:8px;border:1px solid var(--line2);border-radius:10px;margin-bottom:8px;cursor:pointer}
.photo:hover{border-color:var(--line3)}.photo .th{width:54px;height:36px;border-radius:6px;background:var(--s3);flex:none}
.paper{background:var(--paper);color:#1a1a1a;border-radius:4px;padding:14px 16px;font-family:var(--mono);font-size:12.5px;line-height:1.7;
box-shadow:0 6px 24px rgba(0,0,0,.4);transform:rotate(-.6deg)}
.paper mark{background:var(--orange);color:#120700;padding:0 4px}
/* eval */
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.tile{background:var(--s1);border:1px solid var(--line);border-radius:14px;padding:16px}
.tile .l{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--muted);text-transform:uppercase}
.tile .v{font-family:var(--display);font-weight:800;font-size:30px;margin:6px 0 2px}.tile .s{font-size:12px;color:var(--muted)}
.pass{color:var(--lime);font-family:var(--mono)}.fail{color:var(--red);font-family:var(--mono)}
.stage{position:relative;height:460px;border-radius:16px;overflow:hidden;background:radial-gradient(120% 90% at 50% 0%,#1C1F27 0%,#08090C 72%)}
.stage:before{content:"";position:absolute;left:14%;right:14%;bottom:40px;height:96px;border-radius:50%;border:2px solid rgba(198,244,50,.5);
background:radial-gradient(closest-side,rgba(198,244,50,.12),rgba(198,244,50,0));pointer-events:none}
#mv-slot{position:absolute;inset:0}
model-viewer{width:100%;height:100%;background:transparent;--poster-color:transparent;--progress-bar-color:#C6F432}
.mv-msg{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--muted);font-family:var(--mono);font-size:12px}
.hs{width:20px;height:20px;border-radius:50%;border:3px solid #08090C;padding:0;cursor:pointer;box-shadow:0 0 0 2px rgba(237,234,227,.7),0 2px 8px rgba(0,0,0,.6);transition:transform .15s}
.hs:hover{transform:scale(1.25)}.hs.sel{width:26px;height:26px;box-shadow:0 0 0 4px #fff,0 0 18px rgba(255,255,255,.6)}
.hs.st3-non_observe{opacity:.7}
.hs:not([data-visible]){opacity:.28}
.st3-endommage{background:#FF6A2B}.st3-contradiction{background:#FF3B3B}.st3-devis_seul{background:#B9A6FF}.st3-intact{background:#C6F432}.st3-non_observe{background:#6E717B}
.presets .pill{padding:5px 11px;font-size:12px}
*:focus-visible{outline:3px solid var(--lime);outline-offset:3px;border-radius:6px}
.pz:focus-visible{outline:none;stroke:#fff;stroke-width:3.5}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.empty{border:1px dashed var(--line3);border-radius:14px;padding:22px;color:var(--muted);text-align:center;font-size:13.5px}
.ctl{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;margin:10px 0}
.ctl .lbl{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--muted);text-transform:uppercase;min-width:84px}
.pill .n{font-family:var(--mono);font-size:11px;color:var(--muted);margin-left:6px}.pill.on .n{color:var(--bg)}
#sort{max-width:100%;min-width:0;text-overflow:ellipsis}
select,#q{background:var(--s1);border:1px solid var(--line2);border-radius:99px;padding:8px 14px;color:var(--ink);font:inherit;font-size:13px}
.tl{position:relative;margin:14px 6px 6px}
.tl .ctx{position:relative;height:30px;margin:22px 0 34px}
.tl .bar{position:absolute;top:13px;height:4px;border-radius:2px;background:rgba(198,244,50,.35)}
.tl .axis{position:absolute;left:0;right:0;top:14px;border-top:1px dashed var(--line3)}
.tl .mk{position:absolute;top:6px;width:18px;height:18px;margin-left:-9px;border-radius:50%;border:3px solid var(--bg);cursor:pointer;padding:0}
.tl .zoom{position:relative;height:120px}
.tl .zoom .axis{top:58px}
.tl .ev{position:absolute;transform:translateX(-50%);text-align:center;font-size:12px;min-width:110px}
.tl .ev b{display:block;font-family:var(--mono);font-size:12px}
.tl .ev .dot{width:16px;height:16px;border-radius:50%;margin:6px auto;border:3px solid var(--bg)}
.tl .gap{position:absolute;top:56px;height:6px;border-radius:3px}
.tl .gap.bad{background:var(--red)}.tl .gap.ok{background:rgba(198,244,50,.45)}
.cmp{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
.cmp figure{margin:0;background:var(--bg);border:1px solid var(--line2);border-radius:12px;padding:10px}
.cmp figcaption{font-family:var(--mono);font-size:11px;color:var(--muted);margin-top:8px}
.cmp img{width:100%;height:auto;display:block;border-radius:6px;background:#fff}
.cmp .pz{cursor:default}
.audit{display:flex;flex-direction:column;gap:4px;margin:14px 0 0;padding:10px 14px;border:1px solid var(--line2);border-radius:12px;background:var(--s1)}
.audit code{font-size:12px;color:var(--lime);overflow-wrap:anywhere}
.form{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.form label{min-width:0;display:flex;flex-direction:column;gap:5px;font-size:12px;color:var(--muted);font-family:var(--mono);letter-spacing:.04em}
.form input,.form select,.form textarea{width:100%;min-width:0;box-sizing:border-box;background:var(--bg);border:1px solid var(--line2);border-radius:10px;padding:9px 11px;color:var(--ink);font:14px var(--body)}
.form .wide{grid-column:1/-1}.form fieldset{border:1px solid var(--line2);border-radius:10px;padding:8px 12px}
.form legend{font-size:12px;color:var(--muted);font-family:var(--mono)}.form .chk{flex-direction:row;align-items:center;gap:8px;color:var(--ink);font-family:var(--body);font-size:13px;margin:4px 0}
.checks{list-style:none;padding:0;margin:0}.checks li{margin:6px 0;font-size:13px}
.scrollx{overflow-x:auto;max-width:100%}
.form .chk input{width:auto;flex:none;accent-color:var(--lime)}
#f-api{flex:1 1 200px;min-width:0;max-width:340px;background:var(--s1);border:1px solid var(--line2);border-radius:99px;padding:8px 14px;color:var(--ink);font:13px var(--mono)}
.btn[disabled]{opacity:.5;cursor:wait}
@media (max-width:700px){.form{grid-template-columns:1fr}}
.grid>*,.dmg>*,.chips>*,.graph>*,.tiles>*,.cards>*{min-width:0}
.cite{overflow-wrap:anywhere}.paper,.attrs,.evtext,td{overflow-wrap:anywhere}
@media (max-width:1240px){.live{display:none}}
@media (max-width:960px){.top{flex-wrap:wrap}.nav{order:3;width:100%;overflow:auto}}
@media (max-width:1100px){.dmg{grid-template-columns:1fr}.graph{grid-template-columns:1fr 1fr}.g-hero,.g2,.detail{grid-template-columns:1fr}
.chain{grid-template-columns:repeat(4,1fr)}.chain:before{display:none}.chips{grid-template-columns:repeat(2,1fr)}}
@media (max-width:700px){.chips{grid-template-columns:1fr 1fr}.chip b{font-size:20px}.part{flex-wrap:wrap}.h-hero{font-size:36px}
.top{flex-wrap:wrap;padding:12px 16px}.nav{order:3;width:100%;overflow:auto}.live{display:none}
main{padding:22px 16px 60px}.graph{grid-template-columns:1fr}.graph svg.edges{display:none}.facts{grid-auto-flow:row}.facts>div+div{border-left:0;border-top:1px solid var(--line)}}
"""

# 2D schematics. Side view: LEFT flank, vehicle front on the left (same convention as the image agent).
SIDE_SVG = """
<svg viewBox="0 0 640 210" role="group" aria-label="Schema vue de cote">
  <g id="side-g">
    <path d="M28,152 L36,120 Q44,102 78,98 L170,94 L214,56 Q226,46 248,45 L398,45 Q424,46 444,60 L494,94 L574,100 Q604,104 611,124 L614,152 Z" fill="#15181F" stroke="#3A3F4B" stroke-width="1.5"/>
    <path d="M222,60 Q230,52 248,52 L318,52 L318,92 L178,92 Z" fill="#1C1F27" stroke="#2A2F3A"/>
    <path d="M326,52 L396,52 Q418,53 436,64 L476,92 L326,92 Z" fill="#1C1F27" stroke="#2A2F3A"/>
    <path data-part="front_bumper" class="pz" d="M28,152 L36,120 Q42,106 58,102 L62,152 Z"/>
    <path data-part="{F}_front_wing" class="pz" d="M62,152 L58,102 Q66,99 80,98 L170,95 L180,95 L180,152 L160,152 A36,36 0 0 0 90,152 Z"/>
    <path data-part="{F}_front_door" class="pz" d="M180,95 L322,95 L322,152 L180,152 Z"/>
    <path data-part="{F}_rear_door" class="pz" d="M322,95 L480,95 L478,152 L322,152 Z"/>
    <path data-part="{F}_rear_wing" class="pz" d="M480,95 L494,96 L574,101 Q596,104 600,118 L600,152 L548,152 A36,36 0 0 0 478,152 Z"/>
    <path data-part="rear_bumper" class="pz" d="M600,118 Q608,124 611,130 L614,152 L600,152 Z"/>
    <circle cx="125" cy="156" r="30" fill="#08090C" stroke="#3A3F4B" stroke-width="2"/><circle cx="125" cy="156" r="12" fill="#1C1F27"/>
    <circle cx="513" cy="156" r="30" fill="#08090C" stroke="#3A3F4B" stroke-width="2"/><circle cx="513" cy="156" r="12" fill="#1C1F27"/>
  </g>
</svg>"""

TOP_SVG = """
<svg viewBox="0 0 640 260" role="group" aria-label="Schema vue de dessus">
  <rect x="20" y="30" width="598" height="200" rx="46" fill="#15181F" stroke="#3A3F4B" stroke-width="1.5"/>
  <path data-part="front_bumper" class="pz" d="M66,32 Q24,36 22,130 Q24,224 66,228 L52,228 L52,32 Z M52,32 L66,32 L66,228 L52,228 Z"/>
  <rect data-part="front_hood" class="pz" x="68" y="76" width="134" height="108" rx="10"/>
  <rect data-part="right_front_wing" class="pz" x="68" y="32" width="134" height="42"/>
  <rect data-part="left_front_wing" class="pz" x="68" y="186" width="134" height="42"/>
  <rect data-part="right_front_door" class="pz" x="204" y="32" width="128" height="38"/>
  <rect data-part="left_front_door" class="pz" x="204" y="190" width="128" height="38"/>
  <rect data-part="right_rear_door" class="pz" x="334" y="32" width="128" height="38"/>
  <rect data-part="left_rear_door" class="pz" x="334" y="190" width="128" height="38"/>
  <rect data-part="right_rear_wing" class="pz" x="464" y="32" width="112" height="42"/>
  <rect data-part="left_rear_wing" class="pz" x="464" y="186" width="112" height="42"/>
  <rect x="204" y="72" width="258" height="116" rx="14" fill="#1C1F27" stroke="#2A2F3A"/>
  <rect data-part="rear_tailgate" class="pz" x="464" y="76" width="112" height="108" rx="10"/>
  <path data-part="rear_bumper" class="pz" d="M578,32 Q614,40 616,130 Q614,220 578,228 Z"/>
  <text x="333" y="135" text-anchor="middle" font-size="12" fill="#6E717B" font-family="monospace">habitacle</text>
  <text x="8" y="134" font-size="11" fill="#8C8F9A" font-family="monospace" transform="rotate(-90 8 134)" text-anchor="middle">AVANT</text>
  <text x="634" y="134" font-size="11" fill="#8C8F9A" font-family="monospace" transform="rotate(90 634 134)" text-anchor="middle">ARRIERE</text>
  <text x="333" y="20" text-anchor="middle" font-size="11" fill="#8C8F9A" font-family="monospace">FLANC DROIT</text>
  <text x="333" y="252" text-anchor="middle" font-size="11" fill="#8C8F9A" font-family="monospace">FLANC GAUCHE</text>
</svg>"""

JS = r"""
window.onerror = (m, src, line) => { document.body.setAttribute('data-err', m + ' @' + line); };
const DATA = JSON.parse(document.getElementById('data').textContent);
const RUNS = DATA.runs, TH = DATA.meta.thresholds, MET = DATA.meta.metrics;
const S = {view:'home', i:null, route:'all', group:'Cas fournis', dec:'all', risk:'all', sort:'priority', q:'', part:null, flank:'left', photo:null};
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const eur = v => v==null ? '—' : new Intl.NumberFormat('fr-FR',{maximumFractionDigits:0}).format(v)+' €';
const fx = (v,d=2) => v==null ? '—' : Number(v).toFixed(d);
const pct = v => v==null ? '—' : (Math.round(v*1000)/10).toString().replace('.',',')+' %';
const ROUTE = {automatic:['Automatique','b-lime','var(--lime)'], human_review:['Revue humaine','b-violet','var(--violet)'], fraud_review:['Revue fraude','b-orange','var(--orange)']};
const STATE = {endommage:'ENDOMMAGÉ', contradiction:'CONTRADICTION', devis_seul:'DEVIS SEUL', intact:'INTACT (AFFIRMÉ)', non_observe:'NON OBSERVÉ'};
const PERIL = {collision:'Collision', mechanical_failure:'Panne mécanique', theft:'Vol', glass:'Bris de glace', fire:'Incendie', unknown:'Péril inconnu'};
function stampFor(d){ if(d.decision==='covered' && d.route==='automatic') return ['Couvert','var(--lime)'];
  if(d.decision==='not_covered') return ['Non couvert','var(--ink3)']; if(d.route==='fraud_review') return ['Fraude ?','var(--orange)'];
  if(d.decision==='covered') return ['Couvert · à valider','var(--violet)']; return ['Humain','var(--violet)']; }
function evIdFor(c){ return /^C-\d\d$/.test(c) ? 'ev-clause-'+c.toLowerCase() : c; }
function cur(){ return S.i==null ? undefined : RUNS[S.i]; }
const CLAIM_VIEWS=['claim','damage'];
/* bar shown inside an open claim: breadcrumb + the claim's own tabs (Dossier | Dommages); sticky under the header */
function claimBar(r, which){
  return `<div class="claimbar">${backBtn()}<nav class="crumb" aria-label="fil d'Ariane"><a data-go="home" href="#home">Dossiers</a> / <a data-go="claim|${S.i}" href="#claim/${encodeURIComponent(r.claim_id)}">${esc(r.claim_id)}</a> / <span aria-current="page">${which==='claim'?'Dossier':'Dommages'}</span></nav>
    <span class="sp"></span><div class="subtabs" role="tablist" aria-label="vues du dossier ${esc(r.claim_id)}">
      <button class="pill ${which==='claim'?'on':''}" role="tab" aria-selected="${which==='claim'}" ${which==='claim'?'':`data-go="claim|${S.i}"`}>Dossier</button>
      <button class="pill ${which==='damage'?'on':''}" role="tab" aria-selected="${which==='damage'}" ${which==='damage'?'':`data-go="damage|${S.i}"`}>Dommages</button></div></div>`;
}
function viewNoClaim(){
  return `<div class="card noclaim" role="status"><div class="kicker">Aucun dossier sélectionné</div>
    <div class="h-xl" style="font-size:clamp(24px,3vw,38px);margin:8px 0">Choisissez un dossier dans le centre de commande</div>
    <p class="muted" style="max-width:640px">Les vues « Dossier » et « Dommages » portent sur un dossier précis. Aucun dossier n'est affiché par défaut${S.missing?` : l'identifiant <code class="mono">${esc(S.missing)}</code> ne correspond à aucun dossier du portail`:''}.</p>
    <div class="row" style="margin-top:14px">${depth()>0?backBtn():''}<button class="btn primary" data-go="home">Aller au centre de commande →</button><button class="btn" data-go="deposit">Analyser un nouveau dossier</button></div></div>`;
}
function citeBtn(c, run){ const ok = run.evidences.some(e=>e.id===evIdFor(c));
  return `<button class="cite ${ok?'':'bad'}" data-ids="${esc(c)}" title="${ok?'surligner la preuve':'absente de l\'EvidenceStore'}">${esc(c)}</button>`; }
function linkify(t, run){ return esc(t).replace(/\b(C-\d\d|ev-[a-z0-9-]+)\b/g, m=>citeBtn(m, run)); }
function highlight(ids, btn){
  document.querySelectorAll('.hl').forEach(n=>n.classList.remove('hl'));
  document.querySelectorAll('.cite.on').forEach(n=>n.classList.remove('on'));
  if(btn) btn.classList.add('on');
  let first=null;
  ids.forEach(id=>{ const k=evIdFor(id);
    document.querySelectorAll(`[data-ev="${CSS.escape(k)}"]`).forEach(n=>{ n.classList.add('hl'); if(!first && n.tagName==='TR') first=n; }); });
  if(first){ const dt=first.closest('details[data-fold]'); if(dt && !dt.open){ dt.open=true; S.open[dt.dataset.fold]=true; }
    first.scrollIntoView({behavior:'smooth', block:'center'}); }
}
function bind(root){
  root.querySelectorAll('.cite').forEach(b=>b.onclick=e=>{ e.stopPropagation(); highlight(b.dataset.ids.split(' '), b); });
  root.querySelectorAll('[data-back]').forEach(b=>b.onclick=goBack);
  root.querySelectorAll('[data-go]').forEach(b=>{ b.onclick=e=>{ e.preventDefault(); go(...b.dataset.go.split('|')); };
    if(b.tagName!=='BUTTON'){ b.setAttribute('tabindex','0'); if(!b.getAttribute('role')) b.setAttribute('role','link');
      b.onkeydown=e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); go(...b.dataset.go.split('|')); } }; } });
}
/* history: every view change is one entry (pushState); Back (button or browser) replays the previous state from the URL */
function hashFor(view){ const r=cur(); return '#'+view+(CLAIM_VIEWS.includes(view) && r ? '/'+encodeURIComponent(r.claim_id):''); }
function depth(){ return (history.state && typeof history.state.n==='number') ? history.state.n : 0; }
function go(view, i){ S.view=view; S.missing=null; if(i!==undefined && i!=='' && +i!==S.i){ S.i=+i; S.part=null; }
  const h=hashFor(view);
  try{ if(h!==location.hash) history.pushState({n:depth()+1}, '', h); else history.replaceState({n:depth()}, '', h); }catch(e){}
  render(); window.scrollTo(0,0); }
function goBack(){ if(depth()>0) history.back(); else go('home'); }
function backBtn(){ const has=depth()>0;
  return `<button class="btn back" data-back title="${has?'Revenir à la vue précédente':'Aucune vue précédente dans le portail : retour à la liste des dossiers'}">← ${has?'Retour':'Liste des dossiers'}</button>`; }
/* ---------- small SVG helpers ---------- */
function ring(score, evaluable, color, size=40){
  const r=size/2-4, c=2*Math.PI*r;
  if(!evaluable) return `<svg width="${size}" height="${size}" aria-label="non évaluable"><circle cx="${size/2}" cy="${size/2}" r="${r}" fill="none" stroke="#3A3F4B" stroke-width="3" stroke-dasharray="3 4"/><text x="50%" y="54%" text-anchor="middle" dominant-baseline="middle" fill="#8C8F9A" font-size="11" font-family="monospace">?</text></svg>`;
  return `<svg width="${size}" height="${size}"><circle cx="${size/2}" cy="${size/2}" r="${r}" fill="none" stroke="#1F232C" stroke-width="3"/><circle cx="${size/2}" cy="${size/2}" r="${r}" fill="none" stroke="${color}" stroke-width="3" stroke-dasharray="${c*score} ${c}" transform="rotate(-90 ${size/2} ${size/2})" stroke-linecap="round"/><text x="50%" y="54%" text-anchor="middle" dominant-baseline="middle" fill="#EDEAE3" font-size="10" font-family="monospace">${score.toFixed(2).replace(/^0/,'')}</text></svg>`;
}
function donut(parts){ const tot=parts.reduce((a,p)=>a+p.n,0)||1, R=62, C=2*Math.PI*R; let off=0, s='';
  parts.forEach(p=>{ const len=C*p.n/tot; s+=`<circle cx="80" cy="80" r="${R}" fill="none" stroke="${p.c}" stroke-width="18" stroke-dasharray="${len} ${C-len}" stroke-dashoffset="${-off}" transform="rotate(-90 80 80)"/>`; off+=len; });
  return `<svg width="160" height="160" viewBox="0 0 160 160">${s}</svg>`; }
function gauge(score, evaluable){
  const cx=120, cy=118, r=92, a=v=>Math.PI*(1-v), P=v=>[cx+r*Math.cos(a(v)), cy-r*Math.sin(a(v))];
  const arc=(v0,v1,col,w,dash='')=>{ const [x0,y0]=P(v0),[x1,y1]=P(v1); return `<path d="M${x0},${y0} A${r},${r} 0 0 1 ${x1},${y1}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="butt" ${dash}/>`; };
  const tick=(v,col,lab)=>{ const [x0,y0]=[cx+(r-16)*Math.cos(a(v)), cy-(r-16)*Math.sin(a(v))],[x1,y1]=[cx+(r+14)*Math.cos(a(v)), cy-(r+14)*Math.sin(a(v))];
    return `<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" stroke="${col}" stroke-width="2.5"><title>${lab}</title></line>`; };
  const col = !evaluable ? '#8C8F9A' : score>=TH.t_review ? 'var(--orange)' : score>=TH.t_low ? 'var(--violet)' : 'var(--lime)';
  const lab = !evaluable ? 'NON ÉVALUABLE' : score>=TH.t_review ? 'RISQUE ÉLEVÉ' : score>=TH.t_low ? 'RISQUE MOYEN' : 'RISQUE FAIBLE';
  return `<svg class="gauge" viewBox="-10 -6 260 156" width="100%" style="max-width:320px">${arc(0,1,'#1C1F27',16)}
    ${evaluable? arc(0,Math.max(score,0.005),col,16) : arc(0,1,'#3A3F4B',16,'stroke-dasharray="4 5"')}
    ${tick(TH.t_low,'#B9A6FF','t_low '+TH.t_low)}${tick(TH.t_review,'#FF6A2B','t_review '+TH.t_review)}
    <text x="120" y="112" text-anchor="middle" font-size="40" font-weight="800" fill="#EDEAE3">${evaluable? score.toFixed(2) : '?'}</text>
    <text x="120" y="138" text-anchor="middle" font-size="10" fill="${col}" font-family="monospace" letter-spacing="1.5">${lab}</text></svg>
    <div class="legend" style="justify-content:center;margin-top:0"><span><i style="background:#B9A6FF;border-radius:0;width:12px;height:3px"></i>t_low ${TH.t_low} : revue humaine</span><span><i style="background:#FF6A2B;border-radius:0;width:12px;height:3px"></i>t_review ${TH.t_review} : revue fraude</span></div>`;
}
/* ---------- views ---------- */
/* agreed with « gravité » (feminine): gravité modérée, légère, importante, aucune */
const SEV_FR={none:'aucune', minor:'légère', moderate:'modérée', severe:'importante'};
const sevFr=v=>v==null?'—':(SEV_FR[v]||v);
const DEC_L={covered:'Couvert', not_covered:'Non couvert', undetermined:'Indéterminé'};
const RISK_L={low:'Faible', medium:'Moyen', high:'Élevé', unknown:'Inconnu'};
const PRIO={fraud_review:0, human_review:1, automatic:2};
const SORTS={priority:['Priorité (fraude, humaine, auto) puis montant',(a,b)=>(PRIO[a[0].decision.route]-PRIO[b[0].decision.route])||((b[0].facts.declared_eur??-1)-(a[0].facts.declared_eur??-1))||(a[1]-b[1])],
  origin:['Origine puis identifiant',(a,b)=>a[1]-b[1]], id:['Identifiant',(a,b)=>a[0].claim_id.localeCompare(b[0].claim_id)],
  amount:['Montant déclaré, décroissant',(a,b)=>(b[0].facts.declared_eur??-1)-(a[0].facts.declared_eur??-1)],
  score:['Score de fraude, décroissant',(a,b)=>(b[0].fraud.evaluable?b[0].fraud.score:-1)-(a[0].fraud.evaluable?a[0].fraud.score:-1)],
  conf:['Confiance, croissante',(a,b)=>a[0].decision.confidence-b[0].decision.confidence]};
function matches(r, skip){ return (skip==='route'||S.route==='all'||r.decision.route===S.route) && (skip==='group'||S.group==='all'||r.group===S.group)
  && (skip==='dec'||S.dec==='all'||r.decision.decision===S.dec) && (skip==='risk'||S.risk==='all'||r.decision.fraud_risk===S.risk)
  && (!S.q || r.claim_id.toLowerCase().includes(S.q)); }
function filtered(){ return RUNS.map((r,i)=>[r,i]).filter(([r])=>matches(r)).sort(SORTS[S.sort][1]); }
function pills(key, opts, val){ return opts.map(([k,l])=>{ const n=RUNS.filter(r=>matches(r,key) && (k==='all' || val(r)===k)).length;
  return `<button class="pill ${S[key]===k?'on':''}" data-f="${key}" data-v="${esc(k)}" aria-pressed="${S[key]===k}">${esc(l)}<span class="n">${n}</span></button>`; }).join(''); }
/* indicators of the DISPLAYED queue (current filters); amounts are declared by policyholders, nothing is settled */
/* what the reader is looking at: composition of the DISPLAYED list by origin, computed from the data */
const ORIGIN_L={'Cas fournis':['cas fourni par le dépôt','cas fournis par le dépôt'], 'Panne injectée':['panne injectée','pannes injectées'],
  'Test généré':["dossier généré pour l'évaluation","dossiers générés pour l'évaluation"]};
function composition(){
  const L=filtered().map(([r])=>r.group); if(!L.length) return '';
  const parts=[...new Set(RUNS.map(r=>r.group))].map(g=>[g, L.filter(x=>x===g).length]).filter(([,n])=>n>0)
    .map(([g,n])=>{ const l=ORIGIN_L[g]||[g,g]; return n+' '+(n>1?l[1]:l[0]); });
  return parts.length>1? ', dont '+parts.slice(0,-1).join(', ')+' et '+parts[parts.length-1] : ' : '+parts[0];
}
function moreActive(){ const a=[]; if(S.risk!=='all') a.push('Risque : '+(RISK_L[S.risk]||S.risk)); if(S.group!=='all') a.push('Origine : '+S.group);
  return a.length? ` <span class="badge b-lime" title="${esc(a.join(' · '))}">${a.length} actif${a.length>1?'s':''} · ${esc(a.join(' · '))}</span>` : ''; }
function queueTiles(){
  const L=filtered().map(([r])=>r), withAmt=L.filter(r=>r.facts.declared_eur!=null);
  const tot=withAmt.reduce((a,r)=>a+r.facts.declared_eur,0), rev=L.filter(r=>r.decision.route!=='automatic');
  const revAmt=rev.filter(r=>r.facts.declared_eur!=null).reduce((a,r)=>a+r.facts.declared_eur,0);
  return `<div class="tiles qtiles" aria-live="polite">
    <div class="tile"><div class="l">Dossiers affichés</div><div class="v">${L.length}</div><div class="s">selon les filtres ci-dessus</div></div>
    <div class="tile"><div class="l">En revue</div><div class="v">${rev.length}</div><div class="s">${L.filter(r=>r.decision.route==='fraud_review').length} fraude · ${L.filter(r=>r.decision.route==='human_review').length} humaine</div></div>
    <div class="tile"><div class="l">Montant total en jeu ${info(`Somme des montants déclarés par les assurés pour les dossiers affichés${withAmt.length<L.length?` (${L.length-withAmt.length} sans montant)`:''}, dont ${eur(revAmt)} pour les dossiers en revue. Ce ne sont pas des indemnisations accordées : le prototype ne règle aucune somme.`)}</div><div class="v">${eur(tot)}</div><div class="s">montants déclarés, dont ${eur(revAmt)} en revue</div></div></div>`;
}
function viewHome(){
  const n=RUNS.length, bad=RUNS.filter(r=>r.citations_valid===false).length;
  const cnt=k=>RUNS.filter(r=>r.decision.route===k).length;
  const lat=RUNS.map(r=>r.latency_ms).sort((a,b)=>a-b), p95=lat[Math.min(lat.length-1, Math.ceil(0.95*lat.length)-1)];
  const valid=RUNS.filter(r=>r.citations_valid===true).length;
  const groups=[...new Set(RUNS.map(r=>r.group))];
  const off=RUNS.filter(r=>r.group==='Cas fournis');
  return `<section class="grid g-hero">
   <div><div class="kicker">Sinistres automobiles · données synthétiques · hors ligne</div>
    <div class="h-hero">${n} dossiers.<br><span class="lime">${bad}</span> décision sans preuve valide.</div>
    <p class="lead">Chaque verdict remonte à une preuve extraite et à une clause du contrat. Les cas douteux partent chez un humain, jamais dans une accusation automatique.</p>
    <div class="row" style="margin-top:22px"><button class="btn primary" data-go="claim|${RUNS.findIndex(r=>r.decision.route==='fraud_review')}">Ouvrir un dossier en revue fraude →</button>
      <button class="btn" data-go="eval">Voir l'évaluation</button></div></div>
   <div class="card corner"><div class="kicker">Routage des décisions · dossiers de cette page</div>
    <div class="row" style="gap:26px;margin-top:12px">${donut([{n:cnt('automatic'),c:'#C6F432'},{n:cnt('human_review'),c:'#B9A6FF'},{n:cnt('fraud_review'),c:'#FF6A2B'}])}
     <div class="donut-legend"><div><i style="background:var(--lime)"></i>Automatique <b>${cnt('automatic')}</b></div>
      <div><i style="background:var(--violet)"></i>Revue humaine <b>${cnt('human_review')}</b></div>
      <div><i style="background:var(--orange)"></i>Revue fraude <b>${cnt('fraud_review')}</b></div></div></div>
    <div class="stat2">${MET? `<div><b>${pct(1-MET.test.decisions_without_valid_citation_rate)}</b><span class="muted">décisions à citations valides (banc, test)</span></div>
      <div><b>${fx(MET.ops.latency_ms_p95,1)} ms</b><span class="muted">latence p95 (banc d'évaluation)</span></div>`
      : `<div><b>${pct(valid/n)}</b><span class="muted">citations valides, dossiers de cette page</span></div><div><b>—</b><span class="muted">latence : banc non exécuté</span></div>`}</div></div>
  </section>
  <div class="ticker">${off.map(r=>`<span>› <b class="mono">${esc(r.claim_id)}</b> · ${esc(r.decision.decision)} · <span style="color:${ROUTE[r.decision.route][2]}">${esc(r.decision.route)}</span>${r.decision.eligible_amount_eur!=null?' · '+eur(r.decision.eligible_amount_eur)+' éligibles':''}</span>`).join('')}</div>
  <div class="row"><h2 class="h-sec">Dossiers</h2><span class="sp"></span>
    <label class="sr" for="q">Rechercher un identifiant de dossier</label><input id="q" value="${esc(S.q)}" placeholder="rechercher un identifiant" autocomplete="off">
    <label class="sr" for="sort">Trier les dossiers</label><select id="sort">${Object.entries(SORTS).map(([k,[l]])=>`<option value="${k}" ${S.sort===k?'selected':''}>Tri : ${esc(l)}</option>`).join('')}</select></div>
  <div role="group" aria-label="Filtres">
   <div class="ctl"><span class="lbl">Route</span>${pills('route',[['all','Toutes'],['automatic','Automatique'],['human_review','Revue humaine'],['fraud_review','Revue fraude']], r=>r.decision.route)}</div>
   <div class="ctl"><span class="lbl">Décision</span>${pills('dec',[['all','Toutes'],['covered','Couvert'],['not_covered','Non couvert'],['undetermined','Indéterminé']], r=>r.decision.decision)}</div>
   <details class="morefilters" data-fold="morefilters" ${S.open.morefilters?'open':''}><summary>Plus de filtres${moreActive()}</summary>
   <div class="ctl"><span class="lbl">Risque</span>${pills('risk',[['all','Tous'],['low','Faible'],['medium','Moyen'],['high','Élevé'],['unknown','Inconnu']], r=>r.decision.fraud_risk)}</div>
   <div class="ctl"><span class="lbl">Origine</span>${pills('group',[['all','Toutes'],...groups.map(g=>[g,g])], r=>r.group)}</div></details></div>
  ${S.group!=='all'?`<div class="queue-note"><span>Origine : <b>${esc(S.group)}</b>. Également disponibles via le filtre Origine : ${[...new Set(RUNS.map(r=>r.group))].filter(g=>g!==S.group).map(g=>`${esc(g)} (${RUNS.filter(r=>r.group===g).length})`).join(', ')}.</span>
    <button class="pill" data-f="group" data-v="all">Afficher les ${RUNS.length} dossiers</button></div>`:''}
  ${queueTiles()}
  <p class="muted" style="font-size:12.5px;margin:4px 0 14px" aria-live="polite">${filtered().length} dossier(s) affiché(s)${composition()} ${info("États réellement produits par le prototype : décision, route, risque de fraude. Aucun état « en attente » ni « clôturé » : le prototype n'a pas de persistance.")}</p>
  <div class="cards">${filtered().map(([r,i])=>{ const d=r.decision, f=r.facts, [st,col]=stampFor(d);
     const sub = d.route==='automatic' && d.decision==='covered' ? `<span class="lime">${eur(d.eligible_amount_eur)} éligibles</span>`
       : d.decision==='not_covered' ? 'Non couvert · '+esc((d.citations.filter(c=>/^C-/.test(c))).join(' '))
       : d.reasoning_steps.some(s=>s.result==='incomplete') ? '<span class="violet">pièce manquante ou inexploitable</span>'
       : r.consistency.issues.filter(x=>x.severity==='material').length ? `<span class="orange">${r.consistency.issues.filter(x=>x.severity==='material').length} contradiction(s)</span>`
       : '<span class="violet">à valider par un gestionnaire</span>';
     return `<div class="ccard ${d.route==='fraud_review'?'fraud':''}" data-go="claim|${i}" aria-label="Dossier ${esc(r.claim_id)} : ${esc(DEC_L[d.decision])}, ${esc(ROUTE[d.route][0])}, risque ${esc(RISK_L[d.fraud_risk])}">
      <div class="row"><span class="mono muted" style="font-size:12px">${esc(r.claim_id)}</span><span class="sp"></span>${ring(r.fraud.score, r.fraud.evaluable, d.route==='fraud_review'?'#FF6A2B':'#C6F432')}</div>
      <div class="amt">${eur(f.declared_eur)}</div>
      <div class="muted" style="font-size:12.5px">${esc(PERIL[f.peril]||f.peril||'—')} · ${esc(f.incident_date||'date ?')} · ${f.n_photos} photo(s)${f.estimate_eur!=null?' + devis':''}</div>
      ${r.expected? `<div style="font-size:12px">${(r.expected.decision===d.decision&&r.expected.route===d.route)?'<span class="lime mono">conforme à l\'attendu</span>':'<span class="mono" style="color:var(--red)">écart à l\'attendu</span>'}${r.expected.scenario?' <span class="muted">· '+esc(r.expected.scenario)+'</span>':''}</div>`:''}
      <div class="foot"><span style="font-size:12.5px">${sub}</span><span class="stamp" style="color:${col}">${st}</span></div></div>`; }).join('') || '<div class="empty" style="grid-column:1/-1">Aucun dossier ne correspond à ces filtres. <button class="pill" id="reset-f">Réinitialiser les filtres</button></div>'}</div>
  <h2 class="h-sec" style="margin-top:44px">La chaîne</h2>
  <div class="chain">${[['01','Validation','deux formats, Pydantic',''],['02','Spécialistes','formulaire, police, devis, photos',''],['ES','EvidenceStore','preuves typées','es'],
     ['04','Cohérence','contradictions citées',''],['05','Clauses','RAG par clause',''],['06','Fraude','score expliqué','o'],['07','Arbitre aveugle','ou revue humaine','v']]
     .map(([k,t,s,c])=>`<div><div class="dot ${c}">${k}</div><b>${t}</b><span>${s}</span></div>`).join('')}</div>`;
}
function graphHTML(r){
  const d=r.decision, cited=new Set(d.citations.map(evIdFor));
  const issues=r.consistency.issues;
  const evIds=[...new Set([...d.citations.filter(c=>c.startsWith('ev-')), ...issues.flatMap(x=>x.evidence_ids)])].slice(0,12);
  const evs=evIds.map(id=>r.evidences.find(e=>e.id===id)).filter(Boolean);
  const clauses=r.evidences.filter(e=>e.kind==='clause');
  const edges=[];
  issues.forEach((x,k)=>x.evidence_ids.forEach(id=>evIds.includes(id) && edges.push(['ev:'+id,'is:'+k,'#FF6A2B'])));
  const c04=d.citations.includes('C-04');
  issues.forEach((x,k)=>edges.push(['is:'+k, (c04&&x.severity==='material')?'cl:C-04':'dec', x.severity==='material'?'#FF6A2B':'#8C8F9A']));
  evs.forEach(e=>{ if(cited.has(e.id) && !issues.some(x=>x.evidence_ids.includes(e.id))) edges.push(['ev:'+e.id,'dec','rgba(198,244,50,.55)']); });
  clauses.forEach(c=>{ const cid=c.attributes.clause_id; if(d.citations.includes(cid)) edges.push(['cl:'+cid,'dec', cid==='C-04'?'#FF6A2B':'rgba(198,244,50,.7)']); });
  const decCls = d.route==='fraud_review'?'fraud': d.route==='human_review'?'human':'';
  return {edges, html:`<div class="graph" id="graph"><svg class="edges"></svg>
   <div class="gcol"><h4>EvidenceStore · ${d.citations.filter(c=>c.startsWith('ev-')).length} preuves citées sur ${r.evidences.filter(e=>e.kind!=='clause').length}</h4>${evs.map(e=>`<div class="gnode" data-node="ev:${esc(e.id)}" data-ev="${esc(e.id)}" data-ids="${esc(e.id)}"><div class="id">${esc(e.id)} · ${fx(e.confidence)}</div><div class="t">${esc(e.claim.slice(0,90))}</div></div>`).join('')}</div>
   <div class="gcol"><h4>Cohérence</h4>${issues.length? issues.map((x,k)=>`<div class="gnode ${x.severity==='material'?'issue':''}" data-node="is:${k}"><div class="id">${x.severity==='material'?'contradiction':'remarque'} · ${esc(x.code)}</div><div class="t">${esc(x.message.slice(0,110))}</div></div>`).join('') : '<div class="muted" style="font-size:12.5px">Aucune incohérence.</div>'}</div>
   <div class="gcol"><h4>Contrat (RAG)</h4>${clauses.map(c=>{ const cid=c.attributes.clause_id; return `<div class="gnode clause ${d.citations.includes(cid)?'':'dim'}" data-node="cl:${esc(cid)}" data-ev="${esc(c.id)}"><div class="id">${esc(cid)}</div><div class="t">${esc(c.attributes.title)} · <span class="mono" style="font-size:11px">${esc(c.attributes.polarity)}</span>${d.citations.includes(cid)?'':' · non citée'}</div></div>`; }).join('')}</div>
   <div class="gcol"><h4>Arbitre</h4><div class="gnode dec ${decCls}" data-node="dec"><div class="mono" style="font-size:10.5px;letter-spacing:.1em">DÉCISION</div><b>${esc(d.decision)}</b><div class="t">${esc(d.route)}${d.eligible_amount_eur!=null?' · '+eur(d.eligible_amount_eur):''}</div></div></div>
  </div>`};
}
function drawEdges(edges){
  const g=document.getElementById('graph'); if(!g) return; const svg=g.querySelector('svg.edges'); const R=g.getBoundingClientRect();
  const pos=k=>{ const n=g.querySelector(`[data-node="${CSS.escape(k)}"]`); if(!n) return null; const b=n.getBoundingClientRect();
    return {l:b.left-R.left, r:b.right-R.left, y:b.top-R.top+b.height/2}; };
  svg.innerHTML=edges.map(([a,b,col])=>{ const A=pos(a), B=pos(b); if(!A||!B) return ''; const x0=A.r, x1=B.l, mx=(x0+x1)/2;
    return `<path d="M${x0},${A.y} C${mx},${A.y} ${mx},${B.y} ${x1},${B.y}" fill="none" stroke="${col}" stroke-width="1.6" opacity=".9"/>`; }).join('');
}
function timelineHTML(r){
  const E=k=>r.evidences.find(e=>e.kind===k), day=x=>Date.parse(x+'T00:00:00Z')/864e5;
  const win=E('policy_window'), inc=E('incident_date'), est=E('estimate_date'), dec=E('declared_at');
  const ev=[inc&&{k:'inc',l:'Sinistre',d:inc.attributes.incident_date,id:inc.id},
            est&&{k:'est',l:'Devis',d:est.attributes.estimate_date,id:est.id},
            dec&&{k:'dec',l:'Déclaration',d:dec.attributes.declared_at,id:dec.id}].filter(Boolean);
  if(ev.length + (win?2:0) < 2) return `<div class="empty">Pas assez de dates dans l'EvidenceStore pour tracer une ligne de temps.</div>`;
  const TEMP={estimate_predates_incident:['est','inc'], declared_before_incident:['dec','inc'], late_declaration:['inc','dec']};
  const issues=r.consistency.issues.filter(x=>TEMP[x.code]);
  const outside = !!(win && inc && (inc.attributes.incident_date < win.attributes.effective_from || inc.attributes.incident_date > win.attributes.effective_to));
  const bad=new Set(issues.filter(x=>x.severity==='material').flatMap(x=>TEMP[x.code]));
  let ctx='';
  if(win){ const a=day(win.attributes.effective_from), b=day(win.attributes.effective_to);
    const lo=Math.min(a, ...ev.map(e=>day(e.d))), hi=Math.max(b, ...ev.map(e=>day(e.d))), X=v=>4+92*(v-lo)/Math.max(hi-lo,1);
    ctx=`<div class="kicker">Période de validité de la police</div><div class="ctx"><div class="axis"></div>
      <div class="bar" style="left:${X(a)}%;width:${X(b)-X(a)}%;${outside?'background:rgba(255,59,59,.35)':''}"></div>
      <span class="mono muted" style="position:absolute;left:${X(a)}%;top:24px;font-size:11px;transform:translateX(-50%)">${esc(win.attributes.effective_from)}</span>
      <span class="mono muted" style="position:absolute;left:${X(b)}%;top:24px;font-size:11px;transform:translateX(-50%)">${esc(win.attributes.effective_to)}</span>
      ${inc?`<button class="mk" data-ids="${esc(inc.id)}" style="left:${X(day(inc.attributes.incident_date))}%;background:${outside?'var(--red)':'var(--lime)'}" aria-label="Sinistre le ${esc(inc.attributes.incident_date)}${outside?', hors période de validité':', dans la période de validité'}" title="Sinistre ${esc(inc.attributes.incident_date)}"></button>
      <span class="mono" style="position:absolute;left:${X(day(inc.attributes.incident_date))}%;top:-14px;transform:translateX(-50%);font-size:11px;color:${outside?'var(--red)':'var(--lime)'}">Sinistre${outside?' (hors période)':''}</span>`:''}</div>`; }
  let zoom='';
  if(ev.length){ const ds=ev.map(e=>day(e.d)), lo=Math.min(...ds), hi=Math.max(...ds), X=v=>ev.length>1 && hi>lo ? 12+76*(v-lo)/(hi-lo) : 50;
    const ordered=[...ev].sort((a,b)=>day(a.d)-day(b.d));
    const gaps=ordered.slice(1).map((e,k)=>{ const a=ordered[k]; const isBad=bad.has(a.k)&&bad.has(e.k);
      return `<div class="gap ${isBad?'bad':'ok'}" style="left:${X(day(a.d))}%;width:${Math.max(X(day(e.d))-X(day(a.d)),0.5)}%" title="${day(e.d)-day(a.d)} jour(s)"></div>
        <span class="mono" style="position:absolute;top:70px;left:${(X(day(a.d))+X(day(e.d)))/2}%;transform:translateX(-50%);font-size:11px;color:${isBad?'var(--red)':'var(--muted)'}">${day(e.d)-day(a.d)} j</span>`; }).join('');
    zoom=`<div class="kicker">Chronologie du dossier (échelle dilatée)</div><div class="zoom"><div class="axis"></div>${gaps}
      ${ordered.map((e,k)=>`<div class="ev" style="left:${X(day(e.d))}%;top:${k%2? 76 : 0}px">${k%2?'':`<b>${esc(e.l)}</b><span class="mono muted">${esc(e.d)}</span>`}
        <button class="dot" data-ids="${esc(e.id)}" style="display:block;background:${bad.has(e.k)?'var(--red)':'var(--lime)'};${k%2?'margin-top:-26px':'margin-top:6px'}" aria-label="${esc(e.l)} le ${esc(e.d)}${bad.has(e.k)?', impliqué dans une incohérence':''}"></button>
        ${k%2?`<b>${esc(e.l)}</b><span class="mono muted">${esc(e.d)}</span>`:''}</div>`).join('')}</div>`; }
  const msgs=[...issues.map(x=>`<div style="font-size:13px;margin-top:6px"><span class="badge ${x.severity==='material'?'b-red':'b-violet'}">${x.severity==='material'?'incohérence':'remarque'}</span> ${esc(x.message)} ${x.evidence_ids.map(e=>citeBtn(e,r)).join(' ')}</div>`),
    outside?`<div style="font-size:13px;margin-top:6px"><span class="badge b-red">hors période</span> Le sinistre est en dehors de la période de validité de la police. ${citeBtn(inc.id,r)} ${citeBtn(win.id,r)}</div>`:''].join('');
  return `<div class="tl">${ctx}${zoom}</div>${msgs || '<p class="muted" style="font-size:13px;margin:8px 0 0">Aucune incohérence temporelle relevée par l\'auditeur.</p>'}
   <p class="notice">Dates lues uniquement dans l'EvidenceStore (formulaire, devis, police). Cliquer un point surligne la preuve.</p>`;
}
function downloadDossier(r){
  const dossier={claim_id:r.claim_id, exported_at:new Date().toISOString(),
    mention:"Prototype sur données synthétiques : ne constitue pas une décision d'assurance réelle.",
    source:"portail VeriClaim (résultats déjà calculés, aucun recalcul)", decision:r.decision, facts:r.facts,
    evidences:r.evidences, consistency:r.consistency, fraud:r.fraud, parts:r.parts, counterfactual:r.counterfactual,
    audit:{evidence_store_sha256:r.audit_sha256}, trace:r.trace, letter:r.letter, ...(r.duplicates?{duplicates:r.duplicates}:{})};
  const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([JSON.stringify(dossier,null,2)],{type:'application/json'}));
  a.download='dossier_decision_'+r.claim_id.replace(/[^A-Za-z0-9_-]+/g,'_')+'.json'; document.body.appendChild(a); a.click();
  setTimeout(()=>{ URL.revokeObjectURL(a.href); a.remove(); }, 0);
}
/* one-page print sheet (Exporter PDF = browser print, no server, works offline for every claim) */
const MENTION_PDF="Prototype sur données synthétiques : ne constitue pas une décision d'assurance réelle.";
function printSheet(r){
  const d=r.decision, f=r.facts, ev=k=>r.evidences.find(e=>e.kind===k), A=(k,a)=>((ev(k)||{}).attributes||{})[a];
  const byId=Object.fromEntries(r.evidences.map(e=>[e.id,e])), sig=r.fraud.waterfall.filter(s=>s.kind==='signal');
  const cut=t=>{ t=String(t||'—'); return t.length>150? t.slice(0,147)+'…' : t; };
  const rows=d.citations.map(c=>{ const e=byId[evIdFor(c)]; return `<tr><td class="m">${esc(c)}</td><td>${esc(e?e.source_type:'—')}</td><td>${esc(cut(e?e.claim:'absente de l\'EvidenceStore'))}</td></tr>`; }).join('');
  return `<h1>Dossier de décision ${esc(r.claim_id)}</h1>
   <p class="sub">VeriClaim · export du portail le ${esc(new Date().toISOString().slice(0,19).replace('T',' '))} (UTC) · résultats déjà calculés, aucun recalcul · document distinct du rapport officiel</p>
   <p class="warn">${esc(MENTION_PDF)} Un signal de fraude n'est pas une preuve de fraude (C-04).</p>
   <h2>Décision</h2><table><tr><th>décision</th><td>${esc(d.decision)}</td><th>routage</th><td>${esc(d.route)}</td></tr>
     <tr><th>montant éligible</th><td>${d.eligible_amount_eur==null?'—':esc(eur(d.eligible_amount_eur))}</td><th>confiance</th><td>${fx(d.confidence)}</td></tr>
     <tr><th>explication</th><td colspan="3">${esc(d.explanation)}</td></tr></table>
   <h2>Police et dates (EvidenceStore)</h2><table><tr><th>police</th><td>${esc(f.policy_id||'—')} (${esc(A('policy_coverage','product')||'produit inconnu')}) · garanties : ${esc((A('policy_coverage','coverage')||[]).join(', ')||'—')}</td></tr>
     <tr><th>validité</th><td>${esc(A('policy_window','effective_from')||'—')} → ${esc(A('policy_window','effective_to')||'—')}</td></tr>
     <tr><th>sinistre / devis / déclaration</th><td>${esc(f.incident_date||'—')} / ${esc(f.estimate_date||'—')} / ${esc(A('declared_at','declared_at')||'—')}</td></tr></table>
   <h2>Risque de fraude</h2><table><tr><th>score</th><td>${r.fraud.evaluable?fx(r.fraud.score):'non évaluable'} (risque ${esc(d.fraud_risk)})</td></tr>
     <tr><th>signaux</th><td>${sig.length? sig.map(s=>`${esc(s.label)} (+${fx(s.weight)}) : ${esc(s.explanation)} [${s.ids.map(esc).join(', ')}]`).join('<br>') : 'aucun'}</td></tr></table>
   <h2>Preuves et clauses citées</h2><table class="cit"><tr><th>citation</th><th>source</th><th>affirmation</th></tr>${rows}</table>
   <h2>Empreinte d'audit</h2><p class="m">SHA-256 de l'EvidenceStore canonique : ${esc(r.audit_sha256||'—')}</p>`;
}
function setPrintSheet(r){ const ps=document.getElementById('print-sheet'); if(!ps) return;
  if(r){ ps.innerHTML=printSheet(r); document.documentElement.classList.add('ps'); } else { ps.innerHTML=''; document.documentElement.classList.remove('ps'); } }
/* "what remains to check": derived only from issues, missing evidence, fraud signals and parts cited by the estimate
   only. Indicative: no action is recorded by the prototype, so no button pretends to act. */
const TODO_ACT={
  estimate_predates_incident:"Demander un devis établi après la date du sinistre : le devis joint est daté d'avant.",
  amount_gap:"Faire justifier l'écart entre le montant déclaré et le devis (facture ou devis complémentaire).",
  amount_implausible_for_damage:"Faire expertiser le véhicule : le montant déclaré dépasse la fourchette attendue pour la gravité observée.",
  zone_mismatch:"Faire confirmer la zone endommagée : le devis et les photos ne désignent pas la même partie du véhicule.",
  no_visible_damage:"Obtenir une photo où le dommage déclaré est visible.",
  unusable_attachment:"Redemander une photo nette : la photo jointe est inexploitable.",
  early_policy_claim:"Vérifier les circonstances : le sinistre est survenu peu après la prise d'effet de la police.",
  late_declaration:"Demander à l'assuré la raison du délai de déclaration.",
  intake_issue:"Compléter ou corriger les données du formulaire de déclaration.",
  missing_repair_estimate:"Demander un devis de réparation : sans lui, le montant n'est pas chiffrable.",
  missing_photos:"Obtenir au moins une photo du dommage."};
const TODO_KEY={amount_mismatch:'amount_gap', amount_inflation_strong:'amount_gap', amount_inflation_moderate:'amount_gap'};
function todoItems(r){
  const items=new Map();
  const add=(key, act, ids, fact)=>{ const it=items.get(key)||{act, ids:new Set(), facts:new Set()};
    (ids||[]).forEach(i=>it.ids.add(i)); if(fact) it.facts.add(fact); items.set(key, it); };
  r.consistency.issues.forEach(x=>{ const k=TODO_KEY[x.code]||x.code; add(k+(k==='unusable_attachment'||k==='intake_issue'?':'+x.evidence_ids.join():''), TODO_ACT[k]||('Examiner : '+x.message), x.evidence_ids, x.message); });
  r.fraud.waterfall.filter(s=>s.kind==='signal').forEach(s=>{ const k=TODO_KEY[s.label]||s.label; add(k, TODO_ACT[k]||('Examiner le signal '+s.label), s.ids, s.explanation); });
  r.evidences.filter(e=>e.kind==='missing_evidence').forEach(e=>{ const k='missing_'+e.attributes.missing; add(k, TODO_ACT[k]||('Obtenir la pièce manquante : '+e.attributes.missing), [e.id], e.claim); });
  r.parts.filter(p=>p.state==='devis_seul').forEach(p=>add('part:'+p.code, `Obtenir une photo de la pièce « ${p.label} », facturée au devis mais non visible sur les photos.`, p.evidence_ids, null));
  return [...items.values()];
}
function todoHTML(r){
  if(r.decision.route==='automatic') return '';
  const it=todoItems(r);
  return `<div class="card todo" style="margin-bottom:20px"><h3>Ce qu'il reste à vérifier ${info("Dérivé des incohérences, des pièces manquantes et des signaux de fraude de ce dossier. Liste indicative : le prototype n'enregistre aucune action.")}</h3>
    ${it.length? `<ol>${it.map(x=>`<li><div>${esc(x.act)}</div>${x.facts.size?`<div class="muted" style="font-size:12.5px">${[...x.facts].map(esc).join(' · ')}</div>`:''}
      <div class="cites">${[...x.ids].map(c=>citeBtn(c,r)).join(' ')}</div></li>`).join('')}</ol>`
      : `<p style="font-size:13.5px">Aucun point ne découle d'une incohérence, d'une pièce manquante ou d'un signal : le motif de la revue est celui de la décision : « ${linkify(r.decision.explanation, r)} »</p>`}</div>`;
}
function dupBanner(r){
  if(!r.duplicates || !r.duplicates.length) return '';
  const link=id=>{ const i=RUNS.findIndex(x=>x.claim_id===id); return i>=0?`<a data-go="claim|${i}" href="#claim/${encodeURIComponent(id)}">${esc(id)}</a>`:esc(id); };
  return `<div class="dupban" role="alert"><div class="kicker" style="color:var(--orange)">Pièce${r.duplicates.length>1?'s':''} déjà vue${r.duplicates.length>1?'s':''} dans un autre dossier · ${r.duplicates.length} ${info("Registre : les dossiers fournis, dans l'ordre de dépôt (premier vu). Contrôle fait à la génération du portail : la décision de ce dossier a été prise dossier par dossier, sans registre d'historique (désactivé par défaut). Avec l'historique (python demo.py --moment duplicates), ce partage devient une preuve citée et un signal de fraude.")}</div>
    <ul>${r.duplicates.map(x=>`<li><b class="mono">${esc(x.file)}</b> <span class="badge">${esc(x.kind==='pdf'?'devis':x.kind==='image'?'photo':x.kind)}</span> déjà présente dans ${x.seen_in.map(link).join(', ')}
      <span class="muted mono" style="font-size:11.5px" title="SHA-256 ${esc(x.sha256)}">· empreinte ${esc(x.sha256.slice(0,16))}…</span></li>`).join('')}</ul>
  </div>`;
}
/* ---------- density helpers: info icon with tooltip, folded sections that remember their state ---------- */
if(!S.open) S.open={};
function info(text){ return `<span class="info" tabindex="0" role="note" aria-label="${esc(text)}" data-tip="${esc(text)}">i</span>`; }
function fold(key, title, summary, body){
  return `<details class="card fold" data-fold="${key}" ${S.open[key]?'open':''}><summary><span class="ft">${title}</span><span class="fs">${summary}</span></summary><div class="fb">${body}</div></details>`;
}
function viewClaim(){
  const r=cur(), d=r.decision, f=r.facts, cf=r.counterfactual, [st,col]=stampFor(d), G=graphHTML(r);
  const routeLab = d.route==='fraud_review' ? ['Revue fraude','clause C-04'] : d.route==='human_review' ? ['Revue humaine','un gestionnaire tranche'] : [d.decision==='covered'?'Couvert':'Non couvert','décision automatique citée'];
  const sigs=r.fraud.waterfall.filter(s=>s.kind==='signal'); const maxInc=Math.max(0.01,...sigs.map(s=>s.end-s.start));
  const evRows=r.evidences.filter(e=>e.kind!=='clause'), clauses=r.evidences.filter(e=>e.kind==='clause');
  window.__G=G; setTimeout(()=>drawEdges(G.edges), 0); window.onresize=()=>drawEdges(G.edges);
  const nDates=['incident_date','estimate_date','declared_at','policy_window'].filter(k=>r.evidences.some(e=>e.kind===k)).length;
  const nTemp=r.consistency.issues.filter(x=>['estimate_predates_incident','declared_before_incident','late_declaration'].includes(x.code)).length;
  const nIss=r.consistency.issues.length, citedEv=d.citations.filter(c=>c.startsWith('ev-')).length;
  const exp=r.expected? `<span class="badge ${r.expected.decision===d.decision&&r.expected.route===d.route?'b-lime':'b-red'}">attendu : ${esc(r.expected.decision)} / ${esc(r.expected.route)}</span>`:'';
  return `${claimBar(r,'claim')}
  <div class="row chead" style="align-items:flex-start"><div><div class="h-xl">${esc(r.claim_id)}</div>
    <div class="row" style="gap:10px;margin:-4px 0 10px"><span class="muted mono" style="font-size:12px;letter-spacing:.06em">${esc(PERIL[f.peril]||f.peril||'—')} · ${esc(f.policy_id||'police ?')}</span>${exp}</div>
    <div class="facts"><div><div class="l">Éligible</div><div class="v" style="color:${d.eligible_amount_eur!=null?'var(--lime)':'var(--ink)'}">${d.eligible_amount_eur==null?'—':eur(d.eligible_amount_eur)}</div></div>
     <div><div class="l">Sinistre</div><div class="v">${esc(f.incident_date||'—')}</div></div><div><div class="l">Déclaré</div><div class="v">${eur(f.declared_eur)}</div></div>
     <div><div class="l">Devis</div><div class="v">${eur(f.estimate_eur)}</div></div><div><div class="l">Franchise</div><div class="v">${eur(f.deductible_eur)}</div></div>
     <div><div class="l">Confiance</div><div class="v" style="color:${d.confidence<0.7?'var(--orange)':'var(--ink)'}">${fx(d.confidence)}${d.confidence<0.7?' · sous le seuil':''}</div></div></div></div>
   <span class="sp"></span><div class="decide"><div class="stamp big" style="color:${ROUTE[d.route][2]}">${routeLab[0]}<small>${routeLab[1]}</small></div>
     <div class="row exp"><button class="btn" id="dl-json" aria-label="Télécharger le dossier de décision complet au format JSON">Exporter JSON</button>
       <button class="btn" id="dl-pdf" aria-label="Imprimer ou enregistrer en PDF le dossier de décision d'une page">Exporter PDF</button>
       ${info("PDF : impression du navigateur avec une feuille d'une page ; choisir « Enregistrer au format PDF ». JSON : dossier de décision complet. Les deux fonctionnent hors ligne.")}</div>
     ${r.export_pdf?`<a class="mini" href="${esc(r.export_pdf)}" target="_blank" rel="noopener">PDF pré-généré</a>`:''}</div></div>
  <div class="grid g2 core"><div class="card"><h3>Décision et citations ${info('Cliquer une citation surligne la preuve, la clause et le nœud du graphe, et ouvre la section qui la contient.')}</h3>
     <p style="font-size:14.5px;margin-top:0">${linkify(d.explanation, r)}</p><div>${d.citations.map(c=>citeBtn(c,r)).join(' ')}</div></div>
   <div class="card"><h3>Risque de fraude ${info(`Agrégation noisy-OR, prior ${fx(r.fraud.waterfall[0].end)} ; méthode : ${r.fraud.method}. Cliquer un signal surligne ses preuves.`)}</h3>
     <div class="frisk"><div class="gwrap">${gauge(r.fraud.score, r.fraud.evaluable)}</div><div class="sigs">
     ${sigs.length? sigs.map(s=>`<div class="sig" data-ids="${esc(s.ids.join(' '))}" title="${esc(s.explanation)}"><span style="font-size:13px">${esc(s.label)}</span><span class="bar"><i style="width:${100*(s.end-s.start)/maxInc}%"></i></span><span class="v">+${fx(s.end-s.start)}</span></div>`).join('') : '<p class="muted" style="font-size:13px">Aucun signal déclenché (risque résiduel seulement).</p>'}</div></div></div></div>
  ${todoHTML(r)}
  ${dupBanner(r)}
  <div class="folds">
  ${fold('timeline','Ligne de temps', `${nDates} date${nDates>1?'s':''} de l'EvidenceStore${nTemp?` · <span class="orange">${nTemp} incohérence${nTemp>1?'s':''} temporelle${nTemp>1?'s':''}</span>`:' · aucune incohérence temporelle'}`, timelineHTML(r))}
  ${fold('cf','Ce qui changerait la décision', cf? `${cf.what_would_change_the_decision.length} élément${cf.what_would_change_the_decision.length>1?'s':''} · citations effectives ${cf.n_cited_effective}/${cf.n_cited}` : 'non calculé',
     cf? `<p class="notice" style="margin-top:0">Ablation leave-one-out sur l'EvidenceStore : citations effectives <b style="color:var(--ink)">${cf.n_cited_effective}/${cf.n_cited}</b>${cf.redundant_citations.length?' · redondantes : '+cf.redundant_citations.map(c=>citeBtn(c,r)).join(' '):''}</p>
       <ul class="cf" style="margin:8px 0 0;padding-left:18px">${cf.what_would_change_the_decision.length? cf.what_would_change_the_decision.map(s=>`<li>${linkify(s,r)}</li>`).join('') : '<li class="muted">Aucune preuve ne change seule l\'issue.</li>'}</ul>` : '<p class="muted">Non calculé.</p>')}
  ${fold('graph','Graphe des preuves', `${citedEv} preuve${citedEv>1?'s':''} citée${citedEv>1?'s':''} sur ${evRows.length}`,
     `<p class="notice" style="margin:0 0 12px">preuve → contradiction → clause → décision · l'arbitre ne lit que l'EvidenceStore</p>${G.html}`)}
  ${fold('steps',"Étapes de l'arbitre", `${d.reasoning_steps.length} étapes · cohérence : ${esc(r.consistency.status)}${nIss?` · ${nIss} incohérence${nIss>1?'s':''}`:''}${r.error_states.length?' · états : '+r.error_states.map(esc).join(', '):''}`,
     `<div class="steps">${d.reasoning_steps.map(s=>`<span class="s"><b>${esc(s.step)}</b> · ${esc(s.result ?? s.route ?? '')}${s.clause?' '+citeBtn(s.clause,r):''}</span>`).join('<span class="muted">→</span>')}</div>
     <h3 style="margin-top:22px">Cohérence : ${esc(r.consistency.status)}</h3>${r.consistency.issues.length? r.consistency.issues.map(x=>`<div style="padding:6px 0;border-bottom:1px dashed var(--line2);font-size:13px"><span class="badge ${x.severity==='material'?'b-orange':'b-violet'}">${esc(x.severity)}</span> ${esc(x.message)}<br>${x.evidence_ids.map(e=>citeBtn(e,r)).join(' ')}</div>`).join('') : '<p class="muted">Aucune incohérence détectée.</p>'}
     <div class="row" style="margin-top:14px">${r.error_states.map(s=>`<span class="badge">${esc(s)}</span>`).join('')}</div>`)}
  ${fold('audit',"Empreinte d'audit", `SHA-256 <span class="mono">${esc((r.audit_sha256||'—').slice(0,16))}…</span>`,
     `<code class="mono" style="word-break:break-all">${esc(r.audit_sha256||'—')}</code><p class="notice">SHA-256 de l'EvidenceStore canonique : permet de prouver après coup que cette décision a été prise sur cet ensemble de preuves exactement.</p>`)}
  ${fold('evstore','EvidenceStore', `${evRows.length} preuves · ${[...new Set(evRows.map(e=>e.source_type))].length} types de source`,
     `<div style="overflow:auto"><table><thead><tr><th>evidence_id</th><th>source</th><th>affirmation</th><th>conf.</th></tr></thead><tbody>
     ${evRows.map(e=>`<tr data-ev="${esc(e.id)}"><td class="mono"><span class="lime">${esc(e.id)}</span><br><span class="muted">${esc(e.by)}</span></td><td><span class="badge">${esc(e.source_type)}</span><div class="attrs">${esc(e.source_ref)}</div></td><td>${esc(e.claim)}<div class="attrs">${esc(JSON.stringify(e.attributes))}</div></td><td class="mono">${fx(e.confidence)}</td></tr>`).join('')}</tbody></table></div>`)}
  ${fold('clauses','Clauses retrouvées', `${clauses.length} clause${clauses.length>1?'s':''} · ${clauses.map(c=>esc(c.attributes.clause_id)).join(', ')}`,
     `<p class="notice" style="margin:0 0 10px">Texte contractuel reproduit tel que fourni dans le dépôt, en anglais.</p>${clauses.map(c=>`<div class="clause" data-ev="${esc(c.id)}"><b class="mono">${esc(c.attributes.clause_id)}</b> <span class="badge">${esc(c.attributes.polarity)}</span> <span class="muted mono" style="font-size:11px">score ${esc(c.attributes.retrieval_score)}</span><div style="font-size:13px;color:var(--ink2);margin-top:4px">${esc(c.claim)}</div></div>`).join('')}`)}
  ${fold('letter','Lettre générée', `lettre au gestionnaire · trace d'exécution, ${r.trace.length} événements`,
     `<div class="letter">${linkify(r.letter, r).replace(/\n/g,'<br>')}</div>
     <details style="margin-top:14px"><summary>Trace d'exécution · ${r.trace.length} événements</summary><table><tbody>${r.trace.map(t=>`<tr><td class="mono">${esc(t.step)}</td><td>${esc(t.status)}${t.attempt>1?' #'+t.attempt:''}</td><td>${t.state?'<span class="badge b-orange">'+esc(t.state)+'</span>':''}</td><td style="font-size:12px">${esc(t.detail)}</td></tr>`).join('')}</tbody></table></details>`)}
  </div>`;
}
/* ---------- damage view: 3D (model-viewer, local) with automatic 2D fallback ---------- */
const HOT = { front_bumper:[0,0.38,2.40,0,0,1], front_hood:[0,0.86,1.75,0,1,0],
  left_front_wing:[1.13,0.74,1.45,1,0,0], left_front_door:[1.17,0.60,0.45,1,0,0], left_rear_door:[1.17,0.60,-0.40,1,0,0], left_rear_wing:[1.12,0.76,-1.30,1,0,0],
  right_front_wing:[-1.13,0.74,1.45,-1,0,0], right_front_door:[-1.17,0.60,0.45,-1,0,0], right_rear_door:[-1.17,0.60,-0.40,-1,0,0], right_rear_wing:[-1.12,0.76,-1.30,-1,0,0],
  rear_tailgate:[0,0.99,-1.45,0,1,0], rear_bumper:[0,0.40,-1.90,0,0,-1], engine:[0,0.80,1.90,0,1,0] };
const COARSE={left_side:['left_front_wing','left_front_door','left_rear_door','left_rear_wing'], right_side:['right_front_wing','right_front_door','right_rear_door','right_rear_wing'], rear:['rear_bumper','rear_tailgate'], front:['front_bumper','front_hood']};
const PRESETS=[['3/4 avant','35deg 72deg'],['Gauche','90deg 78deg'],['Avant','0deg 80deg'],['Droite','-90deg 78deg'],['Arrière','180deg 80deg'],['3/4 arrière','145deg 72deg']];
const STCOL={endommage:'var(--orange)',contradiction:'var(--red)',devis_seul:'var(--violet)',intact:'var(--lime)',non_observe:'var(--muted)'};
const R3={status:'idle', reason:'', url:null, p:null};
if(S.mode===undefined){ S.mode='3d'; S.auto=true; S.fallback=''; }
function webglOK(){ try{ const c=document.createElement('canvas'); return !!(window.WebGLRenderingContext && (c.getContext('webgl2')||c.getContext('webgl'))); }catch(e){ return false; } }
function loadScript(src){ return new Promise((ok,ko)=>{ const s=document.createElement('script'); s.src=src; s.onload=ok; s.onerror=()=>ko(new Error('fichier local introuvable : '+src)); document.head.appendChild(s); }); }
function ensure3D(){
  if(R3.p) return R3.p;
  R3.p=(async()=>{
    if(new URLSearchParams(location.search).has('no3d')) throw new Error('3D désactivée (paramètre ?no3d)');
    if(!webglOK()) throw new Error('WebGL indisponible sur ce poste');
    await loadScript('vendor/model-viewer-umd.min.js');
    const MV=customElements.get('model-viewer'); if(!MV) throw new Error('model-viewer non chargé');
    // Our model uses no Draco / KTX2 / meshopt compression, so no decoder is ever requested. The Draco and
    // KTX2 decoders are loaded lazily, only for models that need them: point them to local paths anyway so that
    // a future model could never trigger a CDN call. (Setting a meshopt location would load it eagerly: not set.)
    MV.dracoDecoderLocation='vendor/none/'; MV.ktx2TranscoderLocation='vendor/none/';
    await loadScript('vendor/carconcept-glb.js');
    const b64=window.VERICLAIM_CAR_GLB_B64; if(!b64) throw new Error('modèle 3D absent');
    const raw=atob(b64), bin=new Uint8Array(raw.length); for(let k=0;k<raw.length;k++) bin[k]=raw.charCodeAt(k);
    R3.url=URL.createObjectURL(new Blob([bin],{type:'model/gltf-binary'})); R3.status='ready';
  })().catch(e=>{ R3.status='failed'; R3.reason=e.message; throw e; });
  return R3.p;
}
function fallback2D(reason){ S.mode='2d'; S.fallback=reason; document.body.setAttribute('data-3d','fallback'); applyMode(); }
function mount3D(){
  const slot=document.getElementById('mv-slot'); if(!slot || slot.dataset.mounted) return;
  slot.dataset.mounted='1'; slot.innerHTML='<div class="mv-msg">Chargement du modèle 3D local…</div>';
  ensure3D().then(()=>{
    if(!document.getElementById('mv-slot')) return;
    const r=cur();
    const hs=r.parts.filter(p=>HOT[p.code]).map(p=>{ const h=HOT[p.code];
      return `<button class="hs st3-${p.state}${p.code===S.part?' sel':''}" slot="hotspot-${esc(p.code)}" data-hs="${esc(p.code)}" data-position="${h[0]}m ${h[1]}m ${h[2]}m" data-normal="${h[3]}m ${h[4]}m ${h[5]}m" title="${esc(p.label)} · ${STATE[p.state]}" aria-label="${esc(p.label)} : ${STATE[p.state]}"></button>`; }).join('');
    slot.innerHTML=`<model-viewer id="mv" src="${R3.url}" alt="Véhicule 3D ; pastilles colorées selon l'EvidenceStore" camera-controls ${S.auto?'auto-rotate':''}
      auto-rotate-delay="0" rotation-per-second="18deg" interaction-prompt="none" shadow-intensity="1" shadow-softness="0.9" exposure="1.05"
      camera-orbit="35deg 72deg 105%" min-camera-orbit="auto 20deg auto" max-camera-orbit="auto 88deg auto">${hs}</model-viewer>`;
    const mv=document.getElementById('mv');
    // watchdog on REAL time and on loading progress (a slow machine still loading is not a failure)
    let last=performance.now(); const t0=Date.now();
    mv.addEventListener('progress',()=>{ last=performance.now(); });
    const timer=setInterval(()=>{ if(mv.loaded){ clearInterval(timer); return; }
      if(performance.now()-last>20000 && Date.now()-t0>20000){ clearInterval(timer); fallback2D("le modèle 3D ne s'est pas chargé"); } }, 1000);
    mv.addEventListener('load',()=>{ clearInterval(timer); document.body.setAttribute('data-3d','loaded'); });
    mv.addEventListener('error',ev=>{ clearInterval(timer); const se=ev.detail&&ev.detail.sourceError;
      const tgt=se&&se.target; document.body.setAttribute('data-3d-error', [ev.detail&&ev.detail.type, se&&se.type, se&&se.message,
        tgt&&(tgt.src||tgt.currentSrc||tgt.constructor&&tgt.constructor.name)].filter(Boolean).join(' | ').slice(0,300));
      fallback2D('erreur de chargement du modèle 3D'); });
    slot.querySelectorAll('[data-hs]').forEach(b=>b.addEventListener('click',e=>{ e.stopPropagation(); selectPart(b.dataset.hs,false); }));
  }).catch(e=>fallback2D(e.message));
}
function applyMode(){
  const p3=document.getElementById('p3d'), p2=document.getElementById('p2d'); if(!p3||!p2) return;
  p3.style.display = S.mode==='3d' ? '' : 'none'; p2.style.display = S.mode==='2d' ? '' : 'none';
  document.querySelectorAll('[data-mode]').forEach(b=>b.classList.toggle('on', b.dataset.mode===S.mode));
  const fb=document.getElementById('fb-note'); if(fb){ fb.style.display = S.fallback ? '' : 'none'; fb.textContent = S.fallback ? 'Vue 3D indisponible ('+S.fallback+') : schéma 2D affiché.' : ''; }
  if(S.mode==='3d') mount3D();
}
function orientTo(code){
  const h=HOT[code], mv=document.getElementById('mv'); if(!h||!mv||S.mode!=='3d') return;
  setAuto(false);
  const th=Math.atan2(h[0],h[2])*180/Math.PI, ph = h[4]>0.5 ? 42 : 72;
  mv.cameraTarget=`${(h[0]*0.45).toFixed(2)}m ${Math.min(h[1],0.75).toFixed(2)}m ${(h[2]*0.45).toFixed(2)}m`;
  mv.cameraOrbit=`${th.toFixed(1)}deg ${ph}deg 4.8m`;
}
function setAuto(on){ S.auto=on; const mv=document.getElementById('mv'); if(mv) mv.autoRotate=on;
  const b=document.getElementById('auto-btn'); if(b){ b.classList.toggle('on',on); b.textContent = on ? '● Rotation auto' : '○ Rotation auto'; } }
function preset(orbit){ const mv=document.getElementById('mv'); if(!mv) return; mv.cameraTarget='auto'; mv.cameraOrbit=orbit+' auto'; }
function sideSvg(){ const side=SIDE.replace(/\{F\}/g, S.flank);
  return S.flank==='right' ? side.replace('<g id="side-g">','<g id="side-g" transform="translate(640,0) scale(-1,1)">') : side; }
function detailHTML(r, sel){
  return `<div><div class="kicker">Pièce sélectionnée · ${esc(sel.group)}</div><h2>${esc(sel.label)}</h2>
     <span class="stamp" style="color:${STCOL[sel.state]}">${STATE[sel.state]}</span>
     <p style="color:var(--ink2);font-size:14px;margin-top:16px">${esc(sel.note)}</p></div>
    <div><div class="mgrid"><div class="mbox"><div class="l">Gravité</div><div class="v" style="color:${sel.state==='endommage'?'var(--orange)':'var(--ink)'}">${esc(sevFr(sel.severity))}</div></div>
      <div class="mbox"><div class="l">Confiance</div><div class="v">${fx(sel.confidence)}</div><div class="cbar"><i style="width:${(sel.confidence||0)*100}%"></i></div></div></div>
     <div class="mbox" style="margin-top:10px"><div class="l">Preuves citées</div>${sel.evidence_ids.length? sel.evidence_ids.map(id=>{ const e=r.evidences.find(x=>x.id===id); return `<div style="margin-top:6px">${citeBtn(id,r)}${e?`<div class="evtext" data-ev="${esc(id)}">${esc(e.claim)}</div>`:''}</div>`; }).join('') : '<div class="muted" style="font-size:12.5px;margin-top:6px">Aucune preuve ne porte sur cette pièce.</div>'}</div></div>`;
}
function selectPart(code, orient){
  const r=cur(), sel=r.parts.find(p=>p.code===code); if(!sel) return;
  S.part=code;
  const fl = code.startsWith('right') ? 'right' : code.startsWith('left') ? 'left' : S.flank;
  if(fl!==S.flank){ S.flank=fl; const w=document.getElementById('side-wrap'); if(w){ w.innerHTML=sideSvg(); wireSvg(w); }
    document.querySelectorAll('[data-flank]').forEach(b=>b.classList.toggle('on', b.dataset.flank===S.flank)); }
  document.querySelectorAll('.part').forEach(n=>n.classList.toggle('sel', n.dataset.part===code));
  const un=document.querySelector('details.unobs'); if(un && un.querySelector(`.part.sel`)) un.open=true;
  document.querySelectorAll('[data-hs]').forEach(n=>n.classList.toggle('sel', n.dataset.hs===code));
  paintParts();
  const det=document.getElementById('detail'); if(det){ det.innerHTML=detailHTML(r, sel); bind(det); }
  if(orient) orientTo(code);
}
function wireSvg(root){ root.querySelectorAll('#p2d svg [data-part], #side-wrap svg [data-part]').forEach(n=>{ const go_=()=>selectPart(n.dataset.part,false);
  n.addEventListener('click', go_); n.addEventListener('keydown', e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); go_(); } }); }); }
function compareHTML(r){
  const ph=r.photos||[]; if(!ph.length) return `<div class="empty">Aucune photo jointe à ce dossier : rien à comparer.</div>`;
  if(!S.photo || !ph.some(x=>x.file===S.photo)) S.photo=(ph.find(x=>{ const e=r.evidences.find(v=>v.id===x.evidence_id); return e&&e.attributes.severity&&e.attributes.severity!=='none'; })||ph[0]).file;
  const p=ph.find(x=>x.file===S.photo), e=r.evidences.find(v=>v.id===p.evidence_id);
  const tabs=`<div class="row" role="tablist" aria-label="Photos du dossier" style="margin-bottom:12px">${ph.map(x=>`<button class="pill ${x.file===S.photo?'on':''}" role="tab" aria-selected="${x.file===S.photo}" data-cmp="${esc(x.file)}">${esc(x.file)}</button>`).join('')}</div>`;
  const orig = p.svg_b64 ? `<img src="data:image/svg+xml;base64,${p.svg_b64}" alt="Photo originale ${esc(p.file)}">`
    : `<div class="empty">Photo originale non disponible dans ce portail (${esc(p.reason||'format non affichable')}).</div>`;
  let ann='', facts='';
  if(!e){ ann=`<div class="empty">Aucune preuve de l'agent image pour cette photo.</div>`; }
  else if(e.kind==='image_quality'){ ann=`<div class="empty" style="border-color:var(--red)"><span class="badge b-red">${esc(e.attributes.quality)}</span><br>L'agent image a jugé cette photo inexploitable : aucune zone n'est annotée.</div>`;
    facts=`${esc((e.attributes.reasons||[]).join(' ; '))}`; }
  else { const A=e.attributes, view=A.view, side=A.side||'left', dmg=A.severity&&A.severity!=='none';
    const covered = dmg ? new Set([A.zone]) : new Set(Object.keys(HOT).filter(c=>c===A.zone || (COARSE[A.zone]||[]).includes(c)));
    let svg = view==='side' ? SIDE.replace(/\{F\}/g, side) : TOP;
    if(view==='side' && side==='right') svg=svg.replace('<g id="side-g">','<g id="side-g" transform="translate(640,0) scale(-1,1)">');
    svg = svg.replace(/data-part="([a-z_]+)" class="pz"/g, (m0,c)=> covered.has(c) ? `data-part="${c}" class="pz ${dmg?'endommage sev-'+A.severity:'intact'}"` : `data-part="${c}" class="pz non_observe"`);
    ann = `<div aria-label="Lecture de l'agent image sur le schéma">${svg}</div>`;
    facts = `vue ${esc(view)}${A.side?' · flanc '+esc(A.side==='left'?'gauche':'droit'):''} · zone ${esc(A.zone_label||A.zone||'—')} · ${dmg?'gravité '+esc(sevFr(A.severity))+' · surface '+pct(A.damage_area_ratio):'aucun dommage affirmé sur la vue'} · confiance ${fx(e.confidence)}`; }
  return `${tabs}<div class="cmp"><figure>${orig}<figcaption>Photo originale · ${esc(p.file)}</figcaption></figure>
    <figure>${ann}<figcaption>Lecture de l'agent image · ${facts} ${e?citeBtn(e.id,r):''}</figcaption></figure></div>
    <p class="notice">Annotation au niveau de la pièce ${info("L'agent image renvoie une pièce, une gravité et une surface, pas de boîte englobante : l'annotation est donc tracée au niveau de la pièce, sur le schéma de la même vue. Les pièces sur lesquelles l'agent n'affirme rien restent grisées.")}</p>`;
}
function partList(list, sel){ const groups=[...new Set(list.map(p=>p.group))];
  return groups.map(g=>`<div class="grp">${esc(g)}</div>${list.filter(p=>p.group===g).map(p=>`<div class="part ${p.code===sel.code?'sel':''}" data-part="${esc(p.code)}" tabindex="0" role="button"><span class="dot d-${p.state}"></span>${esc(p.label)}<span class="st st-${p.state}">${STATE[p.state]}</span></div>`).join('')}`).join(''); }
function viewDamage(){
  const r=cur(), d=r.decision, f=r.facts, P=r.parts;
  if(!S.part || !P.some(p=>p.code===S.part)){ const pick=P.find(p=>p.state==='endommage')||P.find(p=>p.state==='contradiction')||P.find(p=>p.state==='devis_seul')||P[0]; S.part=pick.code;
    S.flank = (pick.code.startsWith('right')) ? 'right' : 'left'; }
  const sel=P.find(p=>p.code===S.part)||P[0];
  const groups=[...new Set(P.map(p=>p.group))];
  const nd=P.filter(p=>p.state==='endommage').length;
  const imgs=r.evidences.filter(e=>e.kind==='image_damage'||e.kind==='image_quality');
  const est=r.evidences.find(e=>e.kind==='estimate_amount'), estDate=r.evidences.find(e=>e.kind==='estimate_date'), estZone=r.evidences.find(e=>e.kind==='estimate_zone');
  const missing=r.evidences.find(e=>e.kind==='missing_evidence' && e.attributes.missing==='repair_estimate');
  const issueIds=new Set(r.consistency.issues.flatMap(x=>x.evidence_ids));
  const legend=`<div class="legend">${Object.entries(STATE).map(([k,v])=>`<span><i class="d-${k}"></i>${v.toLowerCase()}</span>`).join('')}</div>`;
  return `<div id="dmg-view">${claimBar(r,'damage')}
  <div class="row"><div class="h-xl" style="font-size:clamp(28px,3.6vw,46px)">Évaluation des dommages</div></div>
  <div class="chips"><div class="chip lime"><b>${eur(f.estimate_eur)}</b><span>${f.estimate_ref?'devis '+esc(f.estimate_ref):'aucun devis lisible'}</span></div>
   <div class="chip orange"><b>${nd} pièce${nd>1?'s':''}</b><span>endommagée${nd>1?'s':''} selon les photos</span></div>
   <div class="chip"><b>${f.n_photos} photo${f.n_photos>1?'s':''}</b><span>analysée${f.n_photos>1?'s':''} par l'agent image</span></div>
   <div class="chip"><b>${eur(f.deductible_eur)}</b><span>franchise (C-05)</span></div></div>
  <div class="dmg">
   <div class="card tight parts"><div class="kicker">Pièces · ${P.length}</div>${partList(P.filter(p=>p.state!=='non_observe'), sel)}
    ${P.some(p=>p.state==='non_observe')?`<details class="unobs" ${sel.state==='non_observe'?'open':''}><summary>${P.filter(p=>p.state==='non_observe').length} pièce${P.filter(p=>p.state==='non_observe').length>1?'s':''} non observée${P.filter(p=>p.state==='non_observe').length>1?'s':''}</summary>
      <p class="muted" style="font-size:11.5px;margin:4px 0 0">Aucune preuve ne porte sur ces pièces : ni dommage ni intégrité n'est affirmé.</p>${partList(P.filter(p=>p.state==='non_observe'), sel)}</details>`:''}</div>
   <div><div class="schema">
      <div class="row" style="margin-bottom:10px"><button class="pill" data-mode="3d">Vue 3D</button><button class="pill" data-mode="2d">Schéma 2D</button><span class="sp"></span>
        <span id="fb-note" class="badge b-violet" style="display:none"></span></div>
      <div id="p3d"><div class="row presets" style="margin-bottom:10px">${PRESETS.map(([l,o])=>`<button class="pill" data-preset="${o}">${l}</button>`).join('')}<span class="sp"></span>
          <button class="pill ${S.auto?'on':''}" id="auto-btn">${S.auto?'● Rotation auto':'○ Rotation auto'}</button></div>
        <div class="stage"><div id="mv-slot"></div></div>${legend}
        <p class="notice">Véhicule générique, pastilles colorées selon l'EvidenceStore ${info("Pastilles ancrées sur le modèle, colorées selon l'état dérivé de l'EvidenceStore ; cliquer une pastille sélectionne la pièce, cliquer une pièce de la liste oriente la caméra. Le modèle illustre un véhicule générique : il ne représente pas le véhicule du dossier.")} · Modèle 3D : crédits et licence ${info("Modèle 3D : « Car Concept », Khronos Group, glTF-Sample-Assets, licence CC BY 4.0 — modifié (logo Khronos retiré, géométrie simplifiée et quantifiée, textures réduites). Rendu : model-viewer (Google, Apache-2.0). Fichiers locaux, aucun appel réseau. Détail : results/portal/vendor/ATTRIBUTION.md.")}</p></div>
      <div id="p2d" style="display:none"><div class="row" style="margin-bottom:8px"><span class="kicker">Vue de côté</span><span class="sp"></span>
          <button class="pill ${S.flank==='left'?'on':''}" data-flank="left">Flanc gauche</button><button class="pill ${S.flank==='right'?'on':''}" data-flank="right">Flanc droit</button></div>
        <div id="side-wrap">${sideSvg()}</div><div class="kicker" style="margin:14px 0 6px">Vue de dessus</div>${TOP}${legend}
        <p class="notice">Schéma 2D · cliquer une pièce ${info("L'état de chaque pièce est dérivé de l'EvidenceStore : zone détectée par l'agent image, zones citées au devis, contradictions de l'auditeur.")}</p></div></div>
     <div class="card detail" id="detail">${detailHTML(r, sel)}</div>
     <div class="card" style="margin-top:20px"><h3>Photo originale et zones annotées par l'agent</h3><div id="cmp-wrap">${compareHTML(r)}</div></div></div>
   <div><div class="card tight" style="margin-bottom:16px"><div class="kicker" style="margin-bottom:10px">Décision de l'arbitre</div>
      <div class="row"><span class="stamp" style="color:${stampFor(d)[1]}">${stampFor(d)[0]}</span></div>
      <p style="font-size:13px;color:var(--ink2)">${d.eligible_amount_eur!=null? eur(f.estimate_eur)+' de devis − '+eur(f.deductible_eur)+' de franchise = <b class="lime">'+eur(d.eligible_amount_eur)+'</b> éligibles' : esc(d.route.replace('_',' '))}</p>
      <div>${d.citations.filter(c=>/^C-/.test(c)).map(c=>citeBtn(c,r)).join(' ')} <span class="mono muted" style="font-size:11.5px">confiance ${fx(d.confidence)}</span></div></div>
    <div class="card tight" style="margin-bottom:16px"><div class="kicker" style="margin-bottom:10px">Photos (${imgs.length})</div>
      ${imgs.length? imgs.map(e=>{ const q=e.kind==='image_quality'; const z=e.attributes.zone; const sev=e.attributes.severity;
        return `<div class="photo" data-ev="${esc(e.id)}" data-file="${esc(e.source_ref.split('#')[0])}" ${z?`data-photo="${esc(z)}"`:''} aria-label="Photo ${esc(e.source_ref.split('#')[0])}"><span class="th" style="background:${q?'repeating-linear-gradient(45deg,#1C1F27,#1C1F27 4px,#2A2F3A 4px,#2A2F3A 8px)':sev&&sev!=='none'?'rgba(255,106,43,.35)':'#1C1F27'}"></span>
          <div style="min-width:0"><div class="mono" style="font-size:11.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(e.source_ref.split('#')[0])}</div>
          <div style="font-size:12px" class="muted">${q? '<span class="badge b-red">'+esc(e.attributes.quality)+'</span>' : esc(e.attributes.view||'')+' · '+(sev==='none'?'aucun dommage':'<span class="orange">gravité '+esc(sevFr(sev))+'</span>')}</div></div></div>`; }).join('')
        : '<p class="muted" style="font-size:12.5px">Aucune photo jointe.</p>'}</div>
    <div class="card tight"><div class="kicker" style="margin-bottom:10px">Devis</div>
      ${est? `<div class="paper">DEVIS ${esc(f.estimate_ref||'')}${estDate?' · '+esc(f.estimate_date):''}<br>Zone : ${esc(f.estimate_zone||'—')}<br>Total TTC : ${issueIds.has(est.id)?'<mark>'+eur(f.estimate_eur)+'</mark>':eur(f.estimate_eur)}<br>Date : ${estDate&&issueIds.has(estDate.id)?'<mark>'+esc(f.estimate_date)+'</mark>':esc(f.estimate_date||'—')}</div>
        <div style="margin-top:12px">${[est,estDate,estZone].filter(Boolean).map(e=>citeBtn(e.id,r)).join(' ')}</div>
        <p class="notice">Surligné : valeur impliquée dans une contradiction de l'auditeur.</p>`
        : `<p style="font-size:13px" class="violet">Aucun devis lisible : montant non chiffrable (C-03).</p>${missing?citeBtn(missing.id,r):''}`}</div></div>
  </div></div>`;
}
function wireDamage(m){
  paintParts(); wireSvg(m);
  m.querySelectorAll('.part[data-part]').forEach(n=>{ const go_=()=>selectPart(n.dataset.part,true);
    n.addEventListener('click', go_); n.addEventListener('keydown', e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); go_(); } }); });
  m.querySelectorAll('[data-photo]').forEach(n=>n.addEventListener('click',()=>selectPart(n.dataset.photo,true)));
  const wireCmp=()=>{ document.querySelectorAll('[data-cmp]').forEach(b=>b.onclick=()=>{ S.photo=b.dataset.cmp; const w=document.getElementById('cmp-wrap'); w.innerHTML=compareHTML(cur()); bind(w); wireCmp();
      const t=document.querySelector(`[data-cmp="${CSS.escape(S.photo)}"]`); if(t) t.focus(); }); };
  wireCmp();
  m.querySelectorAll('.photo[data-file]').forEach(n=>{ n.setAttribute('tabindex','0'); n.setAttribute('role','button');
    const show=()=>{ S.photo=n.dataset.file; const w=document.getElementById('cmp-wrap'); w.innerHTML=compareHTML(cur()); bind(w); wireCmp(); };
    n.addEventListener('click',show); n.addEventListener('keydown',e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); n.click(); } }); });
  m.querySelectorAll('[data-flank]').forEach(b=>b.onclick=()=>{ S.flank=b.dataset.flank; const w=document.getElementById('side-wrap'); w.innerHTML=sideSvg(); wireSvg(w); paintParts();
    m.querySelectorAll('[data-flank]').forEach(x=>x.classList.toggle('on', x.dataset.flank===S.flank)); });
  m.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{ if(b.dataset.mode==='3d' && R3.status==='failed') return; S.mode=b.dataset.mode; applyMode(); });
  m.querySelectorAll('[data-preset]').forEach(b=>b.onclick=()=>preset(b.dataset.preset));
  const ab=document.getElementById('auto-btn'); if(ab) ab.onclick=()=>setAuto(!S.auto);
  if(R3.status==='failed'){ S.mode='2d'; S.fallback=R3.reason; }
  applyMode();
}
/* ---------- deposit screen: real call to the local FastAPI, no persistence ---------- */
const DEP = DATA.meta.deposit || {cases:[], policies:[], files:[]};
const D = {api:'http://127.0.0.1:8000', status:'idle', health:null, err:'', busy:false, result:null, resErr:'', form:null};
function blankForm(){ return {claim_id:'DEPOT-'+new Date().toISOString().slice(0,19).replace(/[-:T]/g,''), policy_id:(DEP.policies[0]||{}).policy_id||'',
  date:'', type:'collision', description:'', amount:'', declared_at:'', attachments:[]}; }
function fromCase(c){ return {claim_id:c.claim_id+'-DEPOT', policy_id:c.policy_id||'', date:(c.incident||{}).date||'', type:(c.incident||{}).type||'collision',
  description:(c.incident||{}).description||'', amount:c.estimated_amount_eur??'', declared_at:c.declared_at||'',
  attachments:(c.attachments||[]).map(a=>typeof a==='string'?a:a.path)}; }
function payload(f){ const p={claim_id:f.claim_id||undefined, policy_id:f.policy_id||undefined,
  incident:{date:f.date||undefined, type:f.type||undefined, description:f.description||undefined}, attachments:f.attachments};
  if(f.amount!=='' && f.amount!=null) p.estimated_amount_eur=Number(f.amount); if(f.declared_at) p.declared_at=f.declared_at; return p; }
function preflight(f){ const hasImg=f.attachments.some(a=>/\.(svg|png|jpe?g)$/i.test(a)), hasDoc=f.attachments.some(a=>/\.(txt|pdf)$/i.test(a));
  return [[!!f.claim_id,'identifiant du dossier renseigné','sans identifiant, le serveur renverra invalid_input'],
    [/^\d{4}-\d{2}-\d{2}$/.test(f.date),'date du sinistre valide','date absente : le pipeline demandera une revue humaine'],
    [!!f.policy_id,'police sélectionnée','sans police, revue humaine'],
    [hasImg,'au moins une photo','sans photo exploitable : C-03, revue humaine'],
    [hasDoc,'un devis joint','sans devis : montant non chiffrable, C-03, risque inconnu']]; }
async function apiGet(path){ const ctl=new AbortController(); const t=setTimeout(()=>ctl.abort(),4000);
  try{ const r=await fetch(D.api+path,{signal:ctl.signal}); if(!r.ok) throw new Error('HTTP '+r.status); return await r.json(); } finally{ clearTimeout(t); } }
async function checkApi(){ D.status='checking'; D.err=''; renderDeposit();
  try{ D.health=await apiGet('/health'); D.status='ok'; }
  catch(e){ D.status='down'; D.err=e.name==='AbortError'?'délai dépassé':String(e.message||e); }
  renderDeposit(); }
async function submitClaim(){ readForm(); D.busy=true; D.resErr=''; D.result=null; renderDeposit();
  const ctl=new AbortController(); const t=setTimeout(()=>ctl.abort(),30000);
  try{ const r=await fetch(D.api+'/claims',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload(D.form)),signal:ctl.signal});
    const body=await r.json().catch(()=>null);
    if(!r.ok){ D.resErr='HTTP '+r.status+' : '+(body&&body.detail?(typeof body.detail==='string'?body.detail:JSON.stringify(body.detail)):'réponse invalide'); }
    else { D.result=body; D.status='ok'; } }
  catch(e){ D.status='down'; D.resErr='API non joignable ('+(e.name==='AbortError'?'délai dépassé':String(e.message||e))+'). Démarrez-la : uvicorn vericlaim.api:app --host 127.0.0.1 --port 8000'; }
  finally{ clearTimeout(t); D.busy=false; renderDeposit(); } }
function readForm(){ const g=id=>{ const n=document.getElementById(id); return n?n.value.trim():''; };
  if(!document.getElementById('f-claim')) return;
  D.form={claim_id:g('f-claim'), policy_id:g('f-policy'), date:g('f-date'), type:g('f-type'), description:g('f-desc'), amount:g('f-amount'),
    declared_at:g('f-declared'), attachments:[...document.querySelectorAll('[data-att]:checked')].map(n=>n.dataset.att)}; }
function resultHTML(){
  if(D.busy) return `<div class="empty" aria-live="polite">Analyse en cours par l'API…</div>`;
  if(D.resErr) return `<div class="empty" role="alert" style="border-color:var(--red);color:var(--ink2)"><span class="badge b-red">erreur</span> ${esc(D.resErr)}</div>`;
  if(!D.result) return `<div class="empty">Aucun résultat : remplissez le formulaire puis « Lancer l'analyse ». Le portail n'appelle l'API qu'à ce moment-là.</div>`;
  const res=D.result, d=res.decision, store=res.evidence_store, run={evidences:store.evidences.map(e=>({id:e.evidence_id}))};
  const [st,col]=stampFor(d);
  return `<div class="row" style="align-items:flex-start"><div><div class="kicker">Réponse de l'API · ${esc(d.claim_id)}</div>
      <div class="row" style="margin:8px 0">${decBadge(d)}<span class="badge" style="color:${ROUTE[d.route][2]};border-color:currentColor">${esc(ROUTE[d.route][0])}</span>
        <span class="badge">risque ${esc(RISK_L[d.fraud_risk]||d.fraud_risk)}</span>${res.error_states.map(x=>`<span class="badge b-violet">${esc(x)}</span>`).join('')}</div></div>
      <span class="sp"></span><span class="stamp" style="color:${col}">${st}</span></div>
    <div class="mgrid" style="margin:10px 0"><div class="mbox"><div class="l">montant éligible</div><div class="v">${d.eligible_amount_eur==null?'—':eur(d.eligible_amount_eur)}</div></div>
      <div class="mbox"><div class="l">score fraude</div><div class="v">${d.fraud_score==null?'—':fx(d.fraud_score)}</div></div>
      <div class="mbox"><div class="l">confiance</div><div class="v">${fx(d.confidence)}</div></div>
      <div class="mbox"><div class="l">latence</div><div class="v">${fx(res.latency_ms,1)} ms</div></div></div>
    <p style="font-size:14px">${linkify(d.explanation, run)}</p><div>${d.citations.map(c=>citeBtn(c,run)).join(' ')}</div>
    ${res.audit?`<div class="audit"><span class="kicker">Empreinte d'audit · SHA-256 de l'EvidenceStore canonique</span><code class="mono">${esc(res.audit.evidence_store_sha256)}</code></div>`:''}
    <div class="scrollx"><table style="margin-top:14px"><thead><tr><th>evidence_id</th><th>source</th><th>affirmation</th><th>conf.</th></tr></thead><tbody>
      ${store.evidences.map(e=>`<tr data-ev="${esc(e.evidence_id)}"><td class="mono"><span class="lime">${esc(e.evidence_id)}</span></td><td><span class="badge">${esc(e.source_type)}</span></td><td>${esc(e.claim)}</td><td class="mono">${fx(e.confidence)}</td></tr>`).join('')}</tbody></table></div>
    <details style="margin-top:12px"><summary>Trace · ${res.trace.length} étapes</summary><div class="scrollx"><table><tbody>${res.trace.map(t=>`<tr><td class="mono">${esc(t.step)}</td><td>${esc(t.status)}</td><td>${t.state?'<span class="badge b-orange">'+esc(t.state)+'</span>':''}</td><td style="font-size:12px">${esc(t.detail)}</td></tr>`).join('')}</tbody></table></div></details>
    <div class="row" style="margin-top:12px"><button class="btn" id="dep-dl">Télécharger la réponse (JSON)</button>
      <span class="muted" style="font-size:12px">Résultat non enregistré : le prototype n'a pas de persistance.</span></div>`;
}
function viewDeposit(){
  if(!D.form) D.form=blankForm(); const f=D.form;
  const stat = D.status==='ok' ? `<span class="badge b-lime">API connectée</span> <span class="muted" style="font-size:12px">${D.health?'seuils t_low '+esc(D.health.thresholds.t_low)+' · t_review '+esc(D.health.thresholds.t_review)+' · backend '+esc(D.health.fraud_backend):''}</span>`
    : D.status==='checking' ? `<span class="badge">vérification…</span>`
    : D.status==='down' ? `<span class="badge b-red">API non joignable</span> <span class="muted" style="font-size:12px">${esc(D.err)} — démarrez-la : <code class="mono">uvicorn vericlaim.api:app --host 127.0.0.1 --port 8000</code></span>`
    : `<span class="badge">API non vérifiée</span> <span class="muted" style="font-size:12px">aucun appel tant que vous ne cliquez pas</span>`;
  const checks=preflight(f);
  return `<div class="kicker">Analyse · connectée à l'API locale · aucune persistance</div>
  <div class="h-xl" style="font-size:clamp(28px,3.6vw,46px)">Analyser un dossier</div>
  <p class="lead" style="max-width:820px;color:var(--ink2);margin:6px 0 18px">Composez un dossier à partir des pièces déjà disponibles sur le serveur : <b>aucun fichier n'est téléversé</b>. ${info("L'API locale n'est appelée qu'au clic, et le résultat n'est pas enregistré.")}</p>
  <div class="card" style="margin-bottom:18px"><div class="row"><label class="sr" for="f-api">Adresse de l'API</label><input id="f-api" value="${esc(D.api)}" style="min-width:240px">
    <button class="btn" id="dep-check">Vérifier l'API</button><span class="sp"></span>${stat}</div></div>
  <div class="grid g2" style="align-items:start"><div class="card"><h3>Dossier</h3>
    <div class="row" style="margin-bottom:12px"><label class="sr" for="f-case">Charger un cas de test</label><select id="f-case"><option value="">Charger un cas de test…</option>${DEP.cases.map(c=>`<option value="${esc(c.claim_id)}">${esc(c.claim_id)} · ${esc((c.incident||{}).type||'')}</option>`).join('')}</select>
      <button class="pill" id="dep-reset">Vider</button></div>
    <div class="form">
      <label>Identifiant du dossier<input id="f-claim" value="${esc(f.claim_id)}"></label>
      <label>Police<select id="f-policy"><option value="">— aucune —</option>${DEP.policies.map(p=>`<option value="${esc(p.policy_id)}" ${p.policy_id===f.policy_id?'selected':''}>${esc(p.policy_id)} · ${esc(p.product)} · ${esc((p.coverage||[]).join(', '))}</option>`).join('')}</select></label>
      <label>Date du sinistre<input id="f-date" type="date" value="${esc(f.date)}"></label>
      <label>Événement<select id="f-type">${['collision','mechanical_failure','theft','glass'].map(t=>`<option ${t===f.type?'selected':''}>${t}</option>`).join('')}</select></label>
      <label>Montant déclaré (EUR)<input id="f-amount" type="number" min="0" step="10" value="${esc(f.amount)}"></label>
      <label>Date de déclaration<input id="f-declared" type="date" value="${esc(f.declared_at)}"></label>
      <label class="wide">Description<textarea id="f-desc" rows="2">${esc(f.description)}</textarea></label>
      <fieldset class="wide"><legend>Pièces disponibles sur le serveur (pas de téléversement)</legend>${DEP.files.map(x=>`<label class="chk"><input type="checkbox" data-att="${esc(x.path)}" ${f.attachments.includes(x.path)?'checked':''}> ${esc(x.name)} <span class="badge">${esc(x.kind)}</span></label>`).join('')}</fieldset>
    </div>
    <h3 style="margin-top:16px">Contrôles avant envoi ${info("Les contrôles sont indicatifs : un dossier incomplet est quand même envoyé, et le pipeline le traite comme un état (revue humaine), jamais comme une erreur.")}</h3>
    <ul class="checks">${checks.map(([ok,l,why])=>`<li><span class="badge ${ok?'b-lime':'b-violet'}">${ok?'OK':'!!'}</span> ${esc(l)}${ok?'':` <span class="muted">— ${esc(why)}</span>`}</li>`).join('')}</ul>
    <div class="row" style="margin-top:12px"><button class="btn primary" id="dep-send" ${D.busy?'disabled':''}>Lancer l'analyse →</button></div></div>
   <div class="card" aria-live="polite"><h3>Résultat</h3><div id="dep-result">${resultHTML()}</div></div></div>`;
}
function renderDeposit(){ if(S.view!=='deposit') return; readForm(); render(); }
function wireDeposit(m){
  const api=m.querySelector('#f-api'); if(api) api.onchange=e=>{ D.api=e.target.value.replace(/\/+$/,''); };
  const ck=m.querySelector('#dep-check'); if(ck) ck.onclick=checkApi;
  const se=m.querySelector('#dep-send'); if(se) se.onclick=submitClaim;
  const rs=m.querySelector('#dep-reset'); if(rs) rs.onclick=()=>{ D.form=blankForm(); D.result=null; D.resErr=''; render(); };
  const cs=m.querySelector('#f-case'); if(cs) cs.onchange=e=>{ const c=DEP.cases.find(x=>x.claim_id===e.target.value); if(c){ D.form=fromCase(c); render(); } };
  m.querySelectorAll('.form input, .form select, .form textarea').forEach(n=>n.addEventListener('change',()=>{ readForm(); const ul=m.querySelector('.checks');
    if(ul) ul.innerHTML=preflight(D.form).map(([ok,l,why])=>`<li><span class="badge ${ok?'b-lime':'b-violet'}">${ok?'OK':'!!'}</span> ${esc(l)}${ok?'':` <span class="muted">— ${esc(why)}</span>`}</li>`).join(''); }));
  const dl=m.querySelector('#dep-dl'); if(dl) dl.onclick=()=>{ const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([JSON.stringify(D.result,null,2)],{type:'application/json'}));
    a.download='reponse_api_'+D.result.decision.claim_id.replace(/[^A-Za-z0-9_-]+/g,'_')+'.json'; document.body.appendChild(a); a.click(); setTimeout(()=>{ URL.revokeObjectURL(a.href); a.remove(); },0); };
}
function decBadge(d){ return `<span class="badge ${d.decision==='covered'?'b-lime':d.decision==='not_covered'?'':'b-violet'}">${esc(DEC_L[d.decision]||d.decision)}</span>`; }
function viewEval(){
  if(!MET) return `<div class="kicker">Évaluation</div><div class="h-xl">Pas de résultats</div><p class="lead">Lancer <span class="mono">python eval/run_eval.py</span> puis régénérer le portail.</p>`;
  const ok=MET.official4.filter(c=>c.decision===c.exp_decision&&c.route===c.exp_route&&c.fraud_risk===c.exp_fraud_risk).length;
  const T=MET.test, C=MET.control, O=MET.ops, PT=MET.perturbations;
  return `<div class="kicker">Évaluation · source : ${esc(MET.source)}</div>
  <div class="row" style="align-items:flex-end"><div class="h-hero" style="font-size:clamp(40px,6vw,84px)">${ok}/${MET.official4.length}</div>
    <div class="lead" style="margin-bottom:24px">cas fournis : décision, routage et risque conformes à <span class="mono">expected-results.json</span></div></div>
  <div class="tiles" style="margin-top:10px">
   <div class="tile"><div class="l">Sans citation valide</div><div class="v lime">${pct(T.decisions_without_valid_citation_rate)}</div><div class="s">test · contrôle : ${pct(C.decisions_without_valid_citation_rate)}</div></div>
   <div class="tile"><div class="l">Citations existantes</div><div class="v">${pct(O.citation_existing_rate)}</div><div class="s">dans l'EvidenceStore, ${O.n_runs} exécutions</div></div>
   <div class="tile"><div class="l">Exactitude décision + route</div><div class="v">${fx(T.joint_accuracy,3)}</div><div class="s">test (n=${T.n}) · contrôle décalé ${fx(C.joint_accuracy,3)} (n=${C.n})</div></div>
   <div class="tile"><div class="l">Fraude F1 (règles)</div><div class="v">${fx(MET.fraud_test.f1,3)}</div><div class="s">test · contrôle ${fx(MET.fraud_control.f1,3)}</div></div>
   <div class="tile"><div class="l">Latence moy · p95</div><div class="v">${fx(O.latency_ms_mean,1)} ms</div><div class="s">p95 ${fx(O.latency_ms_p95,1)} ms</div></div>
   <div class="tile"><div class="l">Coût API / dossier</div><div class="v">${eur(O.api_cost)}</div><div class="s">chemin par défaut hors ligne</div></div>
   <div class="tile"><div class="l">Perturbations conformes</div><div class="v">${Math.round(PT.pass_rate*PT.n_runs)}/${PT.n_runs}</div><div class="s">${PT.table.length} types de pannes</div></div>
   <div class="tile"><div class="l">Revue (humaine + fraude)</div><div class="v">${pct(T.human_or_fraud_review_rate)}</div><div class="s">banc adversarial · test ; contrôle ${pct(C.human_or_fraud_review_rate)}</div></div>
   ${MET.flow? `<div class="tile"><div class="l">Automatique sur flux propre</div><div class="v lime">${pct(MET.flow.test.clean_flow.automatic_rate)}</div><div class="s">dossiers honnêtes et complets, test (${MET.flow.test.clean_flow.n_automatic}/${MET.flow.test.clean_flow.n}) · contrôle ${pct(MET.flow.control.clean_flow.automatic_rate)}</div></div>`:''}</div>
  <div class="card" style="margin-top:22px"><h3>Attendu vs obtenu · cas fournis</h3><table><thead><tr><th>cas</th><th>attendu</th><th>obtenu</th><th>citations</th><th>verdict</th></tr></thead><tbody>
   ${MET.official4.map(c=>{ const pass=c.decision===c.exp_decision&&c.route===c.exp_route&&c.fraud_risk===c.exp_fraud_risk; const i=RUNS.findIndex(r=>r.claim_id===c.claim_id);
     return `<tr><td class="mono">${i>=0?`<a data-go="claim|${i}" style="cursor:pointer;text-decoration:underline">${esc(c.claim_id)}</a>`:esc(c.claim_id)}</td><td>${esc(c.exp_decision)} · ${esc(c.exp_route)} · ${esc(c.exp_fraud_risk)}</td>
     <td>${esc(c.decision)} · ${esc(c.route)} · ${esc(c.fraud_risk)}${c.eligible!=null?' · '+eur(c.eligible):''}</td><td class="mono" style="font-size:11.5px">${c.citations.filter(x=>/^C-/.test(x)).join(' ')}</td><td class="${pass?'pass':'fail'}">${pass?'PASS':'ÉCART'}</td></tr>`; }).join('')}</tbody></table></div>
  <div class="folds">${fold('perturb','Cas dégradés et perturbations', `${Math.round(PT.pass_rate*PT.n_runs)}/${PT.n_runs} conformes · ${PT.table.length} perturbations, ${new Set(PT.table.map(t=>t.family)).size} familles`,
  `<table><thead><tr><th>perturbation</th><th>famille</th><th>conformes</th><th>issue typique</th><th>états</th></tr></thead><tbody>
   ${PT.table.map(t=>`<tr><td class="mono">${esc(t.perturbation)}</td><td>${esc(t.family)}</td><td class="${t.pass===t.n?'pass':'fail'}">${t.pass}/${t.n}</td><td>${esc(t.typical_outcome)}</td><td>${t.states.map(s=>`<span class="badge">${esc(s)}</span>`).join(' ')}</td></tr>`).join('')}</tbody></table>
   <p class="notice">Données synthétiques : les scénarios générés connaissent le contrat, une partie des scores mesure la cohérence interne. Détails et limites : results/metrics.md, docs/CONFORMITE.md.</p>`)}</div>`;
}
const SIDE = document.getElementById('side-tpl').innerHTML, TOP = document.getElementById('top-tpl').innerHTML;
function paintParts(){
  const r=cur(); const by=Object.fromEntries(r.parts.map(p=>[p.code,p]));
  document.querySelectorAll('#p2d svg .pz').forEach(n=>{ const p=by[n.dataset.part]; const st=p?p.state:'non_observe';
    n.setAttribute('class', `pz ${st}${p&&p.severity?' sev-'+p.severity:''}${S.part===n.dataset.part?' sel':''}`);
    n.setAttribute('tabindex','0'); n.setAttribute('role','button'); n.setAttribute('aria-label', (p?p.label:n.dataset.part)+' : '+STATE[st]);
    if(!n.querySelector('title')){ const t=document.createElementNS('http://www.w3.org/2000/svg','title'); t.textContent=(p?p.label:n.dataset.part)+' · '+STATE[st]; n.appendChild(t); } });
}
function render(){
  const m=document.getElementById('view');
  const noClaim = CLAIM_VIEWS.includes(S.view) && !cur();
  m.innerHTML = noClaim? viewNoClaim() : S.view==='home'? viewHome() : S.view==='claim'? viewClaim() : S.view==='damage'? viewDamage() : S.view==='deposit'? viewDeposit() : viewEval();
  const navView = CLAIM_VIEWS.includes(S.view) ? 'home' : S.view;   /* a claim belongs to the command centre */
  document.querySelectorAll('.nav button').forEach(b=>{ const on=b.dataset.view===navView; b.classList.toggle('on', on); if(on) b.setAttribute('aria-current','page'); else b.removeAttribute('aria-current'); });
  setHdr(); S.n=depth();
  m.querySelectorAll('details[data-fold]').forEach(dt=>dt.addEventListener('toggle',()=>{ S.open[dt.dataset.fold]=dt.open;
    if(dt.open && dt.dataset.fold==='graph' && window.__G) drawEdges(window.__G.edges); }));
  bind(m);
  m.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{ S[b.dataset.f]=b.dataset.v; render(); const n=document.querySelector(`[data-f="${b.dataset.f}"][data-v="${CSS.escape(b.dataset.v)}"]`); if(n) n.focus(); });
  const so=m.querySelector('#sort'); if(so) so.onchange=e=>{ S.sort=e.target.value; render(); document.getElementById('sort').focus(); };
  const rf=m.querySelector('#reset-f'); if(rf) rf.onclick=()=>{ Object.assign(S,{route:'all',group:'all',dec:'all',risk:'all',q:''}); render(); };
  const q=m.querySelector('#q'); if(q){ q.oninput=e=>{ S.q=e.target.value.toLowerCase(); const pos=e.target.selectionStart; render(); const n=document.getElementById('q'); n.focus(); n.setSelectionRange(pos,pos); }; }
  m.querySelectorAll('.gnode[data-ids], .sig[data-ids], .tl [data-ids]').forEach(n=>{ n.onclick=()=>highlight(n.dataset.ids.split(' ').filter(Boolean));
    if(n.tagName!=='BUTTON'){ n.setAttribute('tabindex','0'); n.setAttribute('role','button');
      n.onkeydown=e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); n.onclick(); } }; } });
  if(S.view==='damage' && !noClaim) wireDamage(m);
  if(S.view==='deposit') wireDeposit(m);
  const dl=m.querySelector('#dl-json'); if(dl) dl.onclick=()=>downloadDossier(cur());
  setPrintSheet(S.view==='claim' && !noClaim ? cur() : null);
  const pp=m.querySelector('#dl-pdf'); if(pp) pp.onclick=()=>{ setPrintSheet(cur()); window.print(); };
}
document.querySelectorAll('.nav button').forEach(b=>b.onclick=()=>go(b.dataset.view));
document.querySelector('.brand').onclick=e=>{ e.preventDefault(); go('home'); };
function setHdr(){ const h=document.querySelector('.top'); if(h) document.documentElement.style.setProperty('--hdr', h.offsetHeight+'px'); }
window.addEventListener('resize', setHdr);
function fromHash(){ const [v,...rest]=decodeURIComponent(location.hash.slice(1)).split('/'); const id=rest.join('/');
  const view=['home','claim','damage','eval','deposit'].includes(v)? v : 'home';
  S.missing=null;
  if(CLAIM_VIEWS.includes(view)){ const i=id? RUNS.findIndex(r=>r.claim_id===id) : -1;
    if(i>=0){ if(i!==S.i){ S.i=i; S.part=null; } } else { S.i=null; S.part=null; S.missing=id||null; } }
  S.view=view; render(); }
window.addEventListener('popstate', ()=>{ if(!history.state){ try{ history.replaceState({n:(S.n||0)+1}, '', location.hash); }catch(e){} }
  S.n=depth(); fromHash(); window.scrollTo(0,0); });
(function init(){ document.getElementById('nrev').textContent = RUNS.filter(r=>r.decision.route!=='automatic').length;
  try{ if(!history.state) history.replaceState({n:0}, '', location.hash||'#home'); }catch(e){} S.n=depth(); fromHash(); })();
"""

LOGO = """<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect x="1" y="1" width="24" height="24" rx="7" fill="#C6F432"/>
<path d="M7 12.5 L11.2 17 L19 8.5" fill="none" stroke="#0A0C05" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>"""


FONTS = [("Unbounded", "unbounded-latin-wght-normal.woff2"), ("Inter", "inter-latin-wght-normal.woff2"),
         ("JetBrains Mono", "jetbrains-mono-latin-wght-normal.woff2")]


def font_faces() -> str:
    """@font-face rules embedding the vendored OFL fonts (results/portal/vendor/fonts) as data URIs.

    Embedding avoids any font request from file:// pages; the .woff2 files and their licences stay vendored."""
    import base64
    from pathlib import Path
    base = Path(__file__).resolve().parents[1] / "results" / "portal" / "vendor" / "fonts"
    rules = []
    for family, fname in FONTS:
        f = base / fname
        if f.exists():
            b64 = base64.b64encode(f.read_bytes()).decode("ascii")
            rules.append(f"@font-face{{font-family:'{family}';font-style:normal;font-weight:100 900;font-display:swap;"
                         f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "\n".join(rules)


def page(data_json: str) -> str:
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VeriClaim - portail de revue</title><style>{font_faces()}
{CSS}</style></head><body>
<header class="top"><a class="brand" data-view="home" href="#home">{LOGO}<b>VERICLAIM</b></a>
<nav class="nav" aria-label="navigation principale"><button data-view="home">Centre de commande</button><button data-view="deposit">Analyser un dossier</button><button data-view="eval">Évaluation</button></nav>
<span class="live">HORS LIGNE · DÉTERMINISTE · <span id="nrev"></span>&nbsp;EN REVUE</span></header>
<main id="view"></main>
<div id="print-sheet" aria-hidden="true"></div>
<footer class="appfoot"><div>Prototype sur données synthétiques : ne constitue pas une décision d'assurance réelle · Un signal de fraude n'est pas une preuve de fraude (C-04)</div><div>Prototype HackShield 2026 · équipe Softmax</div></footer>
<template id="side-tpl">{SIDE_SVG}</template><template id="top-tpl">{TOP_SVG}</template>
<script id="data" type="application/json">{data_json}</script><script>{JS}</script></body></html>"""
