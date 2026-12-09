"""Static review portal: one self-contained HTML file (no CDN, works offline).

    python -m vericlaim.portal            ->  results/portal/index.html

For each claim: decision, route, explanation with CLICKABLE citations (each highlights the
cited evidence / clause), a waterfall of the fraud score (prior -> each signal -> final, with
the review thresholds), consistency issues, arbiter steps, trace and draft letter.
The page only shows what the EvidenceStore and the trace contain (same boundary as the arbiter).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import fraud as fraud_mod
from .intake import load_dataset, load_policies, load_sample_claim
from .orchestrator import ROOT, Orchestrator, RunResult

OUT = ROOT / "results" / "portal" / "index.html"


def waterfall(run: RunResult) -> list[dict]:
    """Sequential noisy-OR decomposition: each signal's increment in score space."""
    steps = [{"label": "prior (risque residuel)", "start": 0.0, "end": fraud_mod.PRIOR, "ids": [], "kind": "prior"}]
    cur = fraud_mod.PRIOR
    for s in sorted(run.store.fraud.signal_details, key=lambda x: -x["weight"]):
        new = 1 - (1 - cur) * (1 - s["weight"])
        steps.append({"label": s["code"], "start": round(cur, 4), "end": round(new, 4), "ids": s["evidence_ids"],
                      "kind": "signal", "weight": s["weight"], "explanation": s["explanation"]})
        cur = new
    return steps


def run_payload(run: RunResult, expected: dict | None = None, group: str = "") -> dict:
    st = run.store
    return {
        "claim_id": run.claim_id, "group": group,
        "decision": run.decision.model_dump(mode="json"),
        "expected": expected,
        "evidences": [{"id": e.evidence_id, "source_type": e.source_type, "source_ref": e.source_ref, "claim": e.claim,
                       "confidence": e.confidence, "kind": e.attributes.get("kind"), "by": e.produced_by,
                       "attributes": {k: v for k, v in e.attributes.items() if k not in ("kind", "text")}}
                      for e in st.evidences],
        "fraud": {"score": st.fraud.score, "evaluable": st.fraud.evaluable, "method": st.fraud.method,
                  "waterfall": waterfall(run)},
        "consistency": {"status": st.consistency.status, "issues": st.consistency.issue_details},
        "trace": [{"step": t.step, "status": t.status, "detail": t.detail, "state": t.error_state.value if t.error_state else None,
                   "attempt": t.attempt, "ms": round(t.duration_ms, 2)} for t in run.trace],
        "letter": run.letter, "latency_ms": round(run.latency_ms, 2), "error_states": run.error_states,
        "counterfactual": run.counterfactual,
    }


def collect(include_generated: bool = True) -> tuple[list[dict], dict]:
    from .faults import HallucinatingArbiter
    orch = Orchestrator(parallel=False)
    ds = ROOT / "data" / "synthetic-dataset"
    expected = {r["claim_id"]: r for r in json.loads((ds / "expected-results.json").read_text(encoding="utf-8"))}
    runs = []
    for c in load_dataset(ds):
        e = expected[c.claim_id]
        rr = orch.run(c)
        orch.explain(rr)
        runs.append(run_payload(rr, {"decision": e["coverage_decision"], "route": e["route"],
                                              "fraud_risk": e["fraud_risk"], "citations": e["required_citations"]},
                                "cas fournis"))
    demo = orch.run(load_sample_claim(ROOT / "data" / "sample-claim", ds / "policies.json"))
    orch.explain(demo)
    runs.append(run_payload(demo, None, "cas fournis"))
    hal = Orchestrator(arbiter=HallucinatingArbiter(), parallel=False).run(load_dataset(ds)[0])
    p = run_payload(hal, None, "pannes injectees")
    p["claim_id"] = hal.claim_id + " (citation inventee rejetee)"
    p["decision"]["claim_id"] = p["claim_id"]
    runs.append(p)
    gen = ROOT / "data" / "generated" / "dev"
    if include_generated and (gen / "labels.jsonl").exists():
        splits = json.loads((gen / "splits.json").read_text(encoding="utf-8"))
        for line in (gen / "labels.jsonl").read_text(encoding="utf-8").splitlines():
            lab = json.loads(line)
            if splits.get(lab["claim_id"]) != "test":
                continue
            r = orch.run(load_sample_claim(gen / lab["claim_id"], gen / "policies.json"))
            orch.explain(r)
            runs.append(run_payload(r, {"decision": lab["decision"], "route": lab["route"], "scenario": lab["scenario"],
                                        "fraud": lab["fraud"], "citations": lab["required_citations"]}, "test genere"))
    meta = {"thresholds": orch.thresholds, "n": len(runs)}
    return runs, meta


CSS = r"""
:root{--bg:#f6f7f9;--panel:#fff;--ink:#1c2430;--muted:#5d6b7a;--line:#dde3ea;--accent:#2a6f97;--accent-soft:#e3eef6;
--ok:#2e7d4f;--ok-soft:#e2f2e8;--warn:#a86b00;--warn-soft:#fbf0d9;--bad:#b23b3b;--bad-soft:#f8e3e3;--hl:#fff1b8;--hl-line:#e0b400;
--bar-prior:#9aa7b4;--bar-sig:#e07a1f;--bar-final:#2a6f97;--mono:ui-monospace,SFMono-Regular,Consolas,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#11161c;--panel:#18202a;--ink:#e6ebf0;--muted:#9aa7b4;
--line:#2a3541;--accent:#6fb3d9;--accent-soft:#1d3342;--ok:#6cc391;--ok-soft:#173326;--warn:#e3b04f;--warn-soft:#3a2d12;
--bad:#ef8a8a;--bad-soft:#3d1d1d;--hl:#4a3d0a;--hl-line:#e0b400;--bar-prior:#5d6b7a;--bar-sig:#e8954a;--bar-final:#6fb3d9}}
:root[data-theme="dark"]{--bg:#11161c;--panel:#18202a;--ink:#e6ebf0;--muted:#9aa7b4;--line:#2a3541;--accent:#6fb3d9;
--accent-soft:#1d3342;--ok:#6cc391;--ok-soft:#173326;--warn:#e3b04f;--warn-soft:#3a2d12;--bad:#ef8a8a;--bad-soft:#3d1d1d;
--hl:#4a3d0a;--hl-line:#e0b400;--bar-prior:#5d6b7a;--bar-sig:#e8954a;--bar-final:#6fb3d9}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{padding:14px 20px;border-bottom:1px solid var(--line);background:var(--panel);display:flex;gap:16px;align-items:baseline;flex-wrap:wrap}
header h1{font-size:18px;margin:0}header .sub{color:var(--muted);font-size:12.5px}
.layout{display:grid;grid-template-columns:300px 1fr;min-height:calc(100vh - 56px)}
aside{border-right:1px solid var(--line);background:var(--panel);overflow:auto;max-height:calc(100vh - 56px);position:sticky;top:0}
.filters{padding:10px;display:flex;gap:6px;flex-wrap:wrap;border-bottom:1px solid var(--line)}
.filters button{border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:999px;padding:3px 10px;font-size:12px;cursor:pointer}
.filters button.on{background:var(--accent);color:#fff;border-color:var(--accent)}
.filters input{flex:1 1 100%;padding:5px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink)}
.group{padding:8px 12px 4px;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
.item{padding:8px 12px;border-bottom:1px solid var(--line);cursor:pointer;display:flex;flex-direction:column;gap:3px}
.item:hover{background:var(--accent-soft)}.item.sel{background:var(--accent-soft);box-shadow:inset 3px 0 0 var(--accent)}
.item .id{font-family:var(--mono);font-size:12.5px}.item .row{display:flex;gap:5px;flex-wrap:wrap}
main{padding:18px 22px;overflow:auto;max-width:1150px}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:11.5px;border:1px solid transparent;white-space:nowrap}
.b-ok{background:var(--ok-soft);color:var(--ok)}.b-warn{background:var(--warn-soft);color:var(--warn)}.b-bad{background:var(--bad-soft);color:var(--bad)}
.b-n{background:var(--accent-soft);color:var(--accent)}.b-muted{border-color:var(--line);color:var(--muted)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:14px}
.card h2{font-size:14px;margin:0 0 10px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.kpi .l{font-size:11.5px;color:var(--muted)}.kpi .v{font-size:18px;font-weight:600}
.cite{font-family:var(--mono);font-size:12px;border:1px solid var(--accent);color:var(--accent);background:transparent;border-radius:5px;
padding:0 5px;margin:1px 2px;cursor:pointer}.cite:hover,.cite.on{background:var(--accent);color:#fff}
.cite.bad{border-color:var(--bad);color:var(--bad)}
table{width:100%;border-collapse:collapse;font-size:12.8px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;font-size:11.5px;text-transform:uppercase}
tr.ev{transition:background .25s}tr.ev.hl,.clause.hl{background:var(--hl);box-shadow:inset 4px 0 0 var(--hl-line)}
td.mono,.mono{font-family:var(--mono);font-size:12px}.attrs{color:var(--muted);font-size:11.5px;font-family:var(--mono);word-break:break-word}
.clause{border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin-bottom:8px;transition:background .25s}
.wf{display:grid;grid-template-columns:200px 1fr 64px;gap:6px 10px;align-items:center;font-size:12.5px}
.wf .lbl{font-family:var(--mono);font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;cursor:pointer}
.wf .track{position:relative;height:20px;background:var(--bg);border-radius:4px;border:1px solid var(--line)}
.wf .bar{position:absolute;top:2px;bottom:2px;border-radius:3px}.wf .val{text-align:right;font-family:var(--mono);font-size:12px}
.wf .th{position:absolute;top:-4px;bottom:-4px;width:0;border-left:2px dashed}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--muted);margin-top:8px}
.legend i{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:4px;vertical-align:-2px}
.steps{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.steps .s{border:1px solid var(--line);border-radius:6px;padding:4px 8px;font-size:12px}
.steps .arrow{color:var(--muted)}
details summary{cursor:pointer;color:var(--accent)}pre{white-space:pre-wrap;font-family:var(--mono);font-size:12px;margin:8px 0 0}
.issue{padding:6px 0;border-bottom:1px dashed var(--line)}.muted{color:var(--muted)}.expl{font-size:14px}
.notice{font-size:12px;color:var(--muted);margin:0 0 12px}
@media (max-width:820px){.layout{grid-template-columns:1fr}aside{position:static;max-height:300px}.wf{grid-template-columns:120px 1fr 56px}main{padding:14px 16px}}
"""

JS = r"""
const DATA = JSON.parse(document.getElementById('data').textContent);
const RUNS = DATA.runs, TH = DATA.meta.thresholds;
let current = null, routeFilter = 'all', q = '';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const routeBadge = r => `<span class="badge ${r==='automatic'?'b-ok':r==='fraud_review'?'b-bad':'b-warn'}">${esc(r)}</span>`;
const decBadge = d => `<span class="badge ${d==='covered'?'b-ok':d==='not_covered'?'b-muted':'b-warn'}">${esc(d)}</span>`;
const riskBadge = r => `<span class="badge ${r==='high'?'b-bad':r==='medium'?'b-warn':r==='unknown'?'b-muted':'b-ok'}">risque ${esc(r)}</span>`;
function conform(run){ const e=run.expected; if(!e) return null; return e.decision===run.decision.decision && e.route===run.decision.route; }
function list(){
  const el=document.getElementById('list'); let html='', g=null;
  RUNS.forEach((r,i)=>{
    const d=r.decision; if(routeFilter!=='all' && d.route!==routeFilter) return;
    if(q && !(r.claim_id.toLowerCase().includes(q) || (r.expected?.scenario||'').includes(q))) return;
    if(r.group!==g){ g=r.group; html+=`<div class="group">${esc(g)}</div>`; }
    const c=conform(r);
    html+=`<div class="item ${current===i?'sel':''}" data-i="${i}"><span class="id">${esc(r.claim_id)}</span>
      <span class="row">${decBadge(d.decision)}${routeBadge(d.route)}${c===null?'':c?'<span class="badge b-ok">conforme</span>':'<span class="badge b-bad">ecart</span>'}</span>
      ${r.expected?.scenario?`<span class="muted" style="font-size:11.5px">${esc(r.expected.scenario)}</span>`:''}</div>`;
  });
  el.innerHTML = html || '<p class="muted" style="padding:12px">Aucun dossier.</p>';
  el.querySelectorAll('.item').forEach(n=>n.onclick=()=>show(+n.dataset.i));
}
function evIdFor(c){ return /^C-\d\d$/.test(c) ? 'ev-clause-'+c.toLowerCase() : c; }
function highlight(ids, btn){
  document.querySelectorAll('.hl').forEach(n=>n.classList.remove('hl'));
  document.querySelectorAll('.cite.on').forEach(n=>n.classList.remove('on'));
  if(btn) btn.classList.add('on');
  let first=null;
  ids.forEach(id=>{ const n=document.getElementById('row-'+evIdFor(id)); if(n){ n.classList.add('hl'); first=first||n; } });
  if(first) first.scrollIntoView({behavior:'smooth', block:'center'});
}
function citeBtn(c, run){
  const exists = run.evidences.some(e=>e.id===evIdFor(c));
  return `<button class="cite ${exists?'':'bad'}" data-ids="${esc(c)}" title="${exists?'afficher la preuve':'absente de l\'EvidenceStore'}">${esc(c)}</button>`;
}
function linkify(text, run){
  return esc(text).replace(/\b(C-\d\d|ev-[a-z0-9-]+)\b/g, m=>citeBtn(m, run));
}
function waterfall(run){
  const w=run.fraud.waterfall; let rows='';
  const thLines = `<span class="th" style="left:${TH.t_low*100}%;border-color:var(--warn)"></span><span class="th" style="left:${TH.t_review*100}%;border-color:var(--bad)"></span>`;
  w.forEach(s=>{
    const color = s.kind==='prior'?'var(--bar-prior)':'var(--bar-sig)';
    rows+=`<div class="lbl" data-ids="${esc(s.ids.join(' '))}" title="${esc(s.explanation||s.label)}">${esc(s.label)}</div>
      <div class="track">${thLines}<div class="bar" style="left:${s.start*100}%;width:${Math.max((s.end-s.start)*100,0.6)}%;background:${color}"></div></div>
      <div class="val">+${(s.end-s.start).toFixed(3)}</div>`;
  });
  const fin=run.fraud.score;
  rows+=`<div class="lbl"><b>score final</b></div><div class="track">${thLines}<div class="bar" style="left:0;width:${Math.max(fin*100,0.6)}%;background:var(--bar-final)"></div></div><div class="val"><b>${fin.toFixed(3)}</b></div>`;
  return `<div class="wf">${rows}</div><div class="legend"><span><i style="background:var(--bar-prior)"></i>prior</span>
    <span><i style="background:var(--bar-sig)"></i>signal (cliquer pour voir ses preuves)</span><span><i style="background:var(--bar-final)"></i>score</span>
    <span><i style="border:2px dashed var(--warn);background:none"></i>t_low = ${TH.t_low}</span><span><i style="border:2px dashed var(--bad);background:none"></i>t_review = ${TH.t_review}</span>
    <span>methode : ${esc(run.fraud.method)}${run.fraud.evaluable?'':' - non evaluable : risque <b>unknown</b>'}</span></div>
    <p class="notice">Agregation noisy-OR : chaque signal ajoute w&middot;(1 - score courant). Un score est une priorite de revue, jamais une preuve de fraude (C-04).</p>`;
}
function cfCard(r){
  const cf=r.counterfactual; if(!cf) return '';
  const items = cf.what_would_change_the_decision.length ? cf.what_would_change_the_decision.map(s=>`<li>${linkify(s, r)}</li>`).join('')
    : '<li class="muted">Aucune preuve ne change seule la decision.</li>';
  return `<div class="card"><h2>Ce qui changerait la decision (ablation leave-one-out)</h2><ul style="margin:0 0 8px 18px;padding:0">${items}</ul>
   <div>Citations effectives : <b>${cf.n_cited_effective} / ${cf.n_cited}</b>${cf.redundant_citations.length?` - redondantes (chacune non suffisante seule a changer l'issue) : ${cf.redundant_citations.map(c=>citeBtn(c,r)).join(' ')}`:''}
   ${cf.decisive_uncited.length?` - <span class="badge b-bad">decisives non citees</span> ${cf.decisive_uncited.map(c=>citeBtn(c,r)).join(' ')}`:''}</div>
   <p class="notice" style="margin-top:6px">On retire une preuve de l'EvidenceStore et on rejoue coherence, RAG, fraude et arbitre (sans relire aucune piece brute).</p></div>`;
}
function show(i){
  current=i; list(); const r=RUNS[i], d=r.decision;
  const clauses=r.evidences.filter(e=>e.kind==='clause'), evs=r.evidences.filter(e=>e.kind!=='clause');
  const exp = r.expected ? `<div class="kpi"><div class="l">attendu</div><div class="v" style="font-size:13px">${esc(r.expected.decision)} / ${esc(r.expected.route)}${r.expected.fraud_risk?' / '+esc(r.expected.fraud_risk):''}</div></div>`:'';
  const steps = d.reasoning_steps.map(s=>`<span class="s"><b>${esc(s.step)}</b> : ${esc(s.result ?? s.route ?? '')}${s.clause?' ('+citeBtn(s.clause,r)+')':''}</span>`).join('<span class="arrow">&rarr;</span>');
  document.getElementById('main').innerHTML = `
  <div class="card"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:10px">
     <span class="mono" style="font-size:16px;font-weight:600">${esc(r.claim_id)}</span>${decBadge(d.decision)}${routeBadge(d.route)}${riskBadge(d.fraud_risk)}
     ${r.error_states.map(s=>`<span class="badge b-muted">${esc(s)}</span>`).join('')}</div>
   <div class="kpis"><div class="kpi"><div class="l">montant eligible</div><div class="v">${d.eligible_amount_eur==null?'-':d.eligible_amount_eur+' EUR'}</div></div>
     <div class="kpi"><div class="l">score fraude</div><div class="v">${d.fraud_score==null?'-':d.fraud_score.toFixed(3)}</div></div>
     <div class="kpi"><div class="l">confiance</div><div class="v">${d.confidence}</div></div>
     <div class="kpi"><div class="l">latence</div><div class="v">${r.latency_ms} ms</div></div>${exp}</div></div>
  <div class="card"><h2>Decision et citations</h2><p class="expl">${linkify(d.explanation, r)}</p>
   <div>Citations : ${d.citations.map(c=>citeBtn(c,r)).join(' ')}</div>
   <p class="notice" style="margin-top:8px">Cliquer une citation surligne la preuve ou la clause correspondante. ${esc(d.disclaimer)}</p></div>
  ${cfCard(r)}
  <div class="card"><h2>Etapes de l'arbitre (ordre fixe)</h2><div class="steps">${steps}</div></div>
  <div class="card"><h2>Cascade du score de fraude</h2>${waterfall(r)}</div>
  <div class="card"><h2>Coherence : ${esc(r.consistency.status)}</h2>${r.consistency.issues.length? r.consistency.issues.map(x=>`<div class="issue"><span class="badge ${x.severity==='material'?'b-bad':'b-warn'}">${esc(x.severity)}</span> <b class="mono">${esc(x.code)}</b> ${esc(x.message)}<br>${x.evidence_ids.map(e=>citeBtn(e,r)).join(' ')}</div>`).join('') : '<p class="muted">Aucune incoherence detectee.</p>'}</div>
  <div class="card"><h2>EvidenceStore - ${evs.length} preuves</h2><table><thead><tr><th>evidence_id</th><th>source</th><th>affirmation</th><th>conf.</th></tr></thead><tbody>
   ${evs.map(e=>`<tr class="ev" id="row-${esc(e.id)}"><td class="mono">${esc(e.id)}<br><span class="muted">${esc(e.by)}</span></td><td><span class="badge b-n">${esc(e.source_type)}</span><br><span class="attrs">${esc(e.source_ref)}</span></td>
     <td>${esc(e.claim)}<div class="attrs">${esc(JSON.stringify(e.attributes))}</div></td><td class="mono">${(+e.confidence).toFixed(2)}</td></tr>`).join('')}</tbody></table></div>
  <div class="card"><h2>Clauses retrouvees (RAG)</h2>${clauses.map(c=>`<div class="clause" id="row-${esc(c.id)}"><b class="mono">${esc(c.attributes.clause_id)}</b> <span class="badge b-n">${esc(c.attributes.polarity)}</span>
     <span class="muted">score ${esc(c.attributes.retrieval_score)} - requete ${esc(c.attributes.query)}</span><div>${esc(c.claim)}</div></div>`).join('')}</div>
  <div class="card"><h2>Trace d'execution</h2><details><summary>${r.trace.length} evenements</summary><table><tbody>${r.trace.map(t=>`<tr><td class="mono">${esc(t.step)}</td><td>${esc(t.status)}${t.attempt>1?' (#'+t.attempt+')':''}</td><td>${t.state?'<span class="badge b-warn">'+esc(t.state)+'</span>':''}</td><td>${esc(t.detail)}</td><td class="mono">${t.ms}</td></tr>`).join('')}</tbody></table></details></div>
  <div class="card"><h2>Projet de lettre</h2><details><summary>afficher</summary><pre>${esc(r.letter)}</pre></details></div>`;
  const m=document.getElementById('main');
  m.querySelectorAll('.cite').forEach(b=>b.onclick=()=>highlight(b.dataset.ids.split(' '), b));
  m.querySelectorAll('.wf .lbl[data-ids]').forEach(b=>b.onclick=()=>highlight(b.dataset.ids.split(' ').filter(Boolean)));
  m.scrollTop=0; window.scrollTo(0,0);
  try{ history.replaceState(null,'','#'+encodeURIComponent(r.claim_id)); }catch(e){}
}
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{routeFilter=b.dataset.r;
  document.querySelectorAll('.filters button').forEach(x=>x.classList.toggle('on',x===b)); list();});
document.getElementById('q').oninput=e=>{q=e.target.value.toLowerCase(); list();};
const h=decodeURIComponent(location.hash.slice(1)); const start=Math.max(0,RUNS.findIndex(r=>r.claim_id===h));
list(); show(start);
"""


def render(runs: list[dict], meta: dict) -> str:
    data = json.dumps({"runs": runs, "meta": meta}, ensure_ascii=False).replace("</", "<\\/")
    n_rev = sum(r["decision"]["route"] != "automatic" for r in runs)
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VeriClaim - portail de revue</title><style>{CSS}</style></head><body>
<header><h1>VeriClaim - portail de revue</h1><span class="sub">{len(runs)} dossiers, dont {n_rev} en revue - seuils t_low={meta['thresholds']['t_low']},
t_review={meta['thresholds']['t_review']} - donnees synthetiques, aucune decision reelle</span></header>
<div class="layout"><aside><div class="filters">
<button data-r="all" class="on">tous</button><button data-r="fraud_review">revue fraude</button><button data-r="human_review">revue humaine</button><button data-r="automatic">automatique</button>
<input id="q" placeholder="filtrer par id ou scenario" aria-label="filtrer"></div><div id="list"></div></aside>
<main id="main"></main></div>
<script id="data" type="application/json">{data}</script><script>{JS}</script></body></html>"""


def build(out: Path = OUT, include_generated: bool = True) -> Path:
    runs, meta = collect(include_generated)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(runs, meta), encoding="utf-8")
    return out


if __name__ == "__main__":
    p = build(include_generated="--no-generated" not in sys.argv)
    print("written", p, f"({p.stat().st_size // 1024} KB)")
