"""Daily dashboard: one self-contained HTML page (no network, no external
files) listing today's matches with a button to each official job page, and
the companies that need a manual look.

Safety: posting titles, locations and reasons are third-party text. They are
embedded as JSON (with <, > and & escaped) and put on the page only through
textContent, never as HTML; links are kept only if they are http(s). A
Content-Security-Policy stops the page loading anything from the network.
"applied" / "not interested" / "checked" marks live in the browser's local
storage only; nothing is submitted anywhere.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from .matching import INDIA_WORDS
from .models import Company, ScanRun
from .reports import company_rows, job_rows, latest_run

SHOWN = ("HIGH MATCH", "POTENTIAL MATCH", "NEEDS HUMAN REVIEW")
MANUAL = {"unsupported": "Check manually", "failed": "Site refused (will retry)", "blocked": "Blocked by robots.txt",
          "needs_review": "Board needs review", "no_portal": "No portal found"}
NEW_WINDOW = timedelta(hours=48)


def safe_url(value: str | None) -> str:
    """Keep a link only if it is a plain http(s) URL with a host."""
    if not value:
        return ""
    p = urlparse(value.strip())
    return value.strip() if p.scheme in ("http", "https") and p.netloc else ""


def region_of(location: str) -> str:
    loc = (location or "").lower()
    if "bengaluru" in loc or "bangalore" in loc:
        return "bengaluru"
    if any(w in loc for w in INDIA_WORDS):
        return "india"
    return "abroad" if loc else "unknown"


def board_url(ats_type: str | None, cfg: dict | None) -> str:
    """Human-facing page for a stored board config (for companies whose scan
    failed, so the user can still look by hand)."""
    cfg = cfg or {}
    if cfg.get("url"):
        return safe_url(cfg["url"])
    if ats_type == "workday" and cfg.get("host") and cfg.get("site"):
        return safe_url(f"https://{cfg['host']}/{cfg['site']}")
    if ats_type == "greenhouse" and cfg.get("token"):
        return safe_url(f"https://job-boards.greenhouse.io/{cfg['token']}")
    if ats_type == "lever" and cfg.get("token"):
        return safe_url(f"https://jobs.lever.co/{cfg['token']}")
    if ats_type == "ashby" and cfg.get("board"):
        return safe_url(f"https://jobs.ashbyhq.com/{cfg['board']}")
    return ""


def short_date(value: str | None) -> str:
    """'2026-12-03T07:37:44-05:00' -> '2026-12-03'; other formats unchanged."""
    value = (value or "").strip()
    return value[:10] if re.match(r"\d{4}-\d{2}-\d{2}", value) else value


CUSTOM_PREFIX = re.compile(r"^Custom portal \S+: no adapter yet\.\s*")


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def collect(session: Session, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    run = latest_run(session)
    jobs = []
    for r in job_rows(session):
        if r["classification"] not in SHOWN:
            continue
        first = _aware(datetime.fromisoformat(r["first_seen"])) if r["first_seen"] else None
        jobs.append({
            "cls": r["classification"], "score": r["score"] if r["score"] != "" else None,
            "company": r["company"], "title": r["title"], "location": r["location"],
            "region": region_of(r["location"]), "posted": short_date(r["posted_at"]), "url": safe_url(r["url"]),
            "apply": safe_url(r["apply_url"]), "reasons": [x for x in r["reasons"].split(" | ") if x],
            "tracker": bool(r["in_tracker"]),
            # posting_guard flagged instruction-like text in the posting
            "warn": bool(r["guard_verdict"]) and not r["guard_verdict"].startswith("posting_guard: clean"),
            "new": bool(first and now - first <= NEW_WINDOW),
        })
    companies = list(session.scalars(select(Company)))
    urls = {c.name: board_url(c.ats_type, c.ats_config) or safe_url(c.career_url) for c in companies}
    manual = [{"company": r["company"], "status": r["scan_status"], "label": MANUAL[r["scan_status"]],
               "reason": CUSTOM_PREFIX.sub("", r["reason"] or ""), "url": urls.get(r["company"], ""), "tier": r["tier"], "priority": r["priority"]}
              for r in company_rows(session) if r["scan_status"] in MANUAL]
    tier_rank = {"Tier 1": 0, "Tier 2": 1, "Tier 3": 2}
    manual.sort(key=lambda m: (m["status"] != "unsupported", tier_rank.get(m["tier"], 9), m["company"].lower()))
    # The newest run that covered (nearly) every company: partial re-runs of a
    # few companies must not make old results look fresh.
    full = None
    total = len(companies)
    for r in session.scalars(select(ScanRun).order_by(ScanRun.id.desc())):
        if total and len(r.company_scans) >= 0.9 * total:
            full = r
            break

    def run_info(r):
        if r is None:
            return None
        return {"id": r.id, "status": r.status, "companies": len(r.company_scans),
                "started": _aware(r.started_at).isoformat(timespec="seconds"),
                "finished": _aware(r.finished_at).isoformat(timespec="seconds") if r.finished_at else None}

    return {
        "generated": now.isoformat(timespec="seconds"),
        "scan": run_info(full), "latest": run_info(run), "total_companies": total,
        "jobs": [j for j in jobs if j["url"]],
        "manual": manual,
    }


def _embed(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def render(data: dict) -> str:
    return TEMPLATE.replace("__DATA__", _embed(data))


def write(session: Session, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "index.html"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(render(collect(session)), encoding="utf-8")
    tmp.replace(path)
    return path


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<meta name="referrer" content="no-referrer">
<title>Daily job search</title>
<style>
  :root { --bg:#f7f7f5; --card:#fff; --ink:#1f2328; --muted:#5f6670; --line:#e3e3df; --accent:#1f6f5c;
          --high:#1f6f5c; --pot:#8a6d1a; --rev:#5a5f9e; --warn:#a4452c; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#16181b; --card:#1e2125; --ink:#e8e8e6; --muted:#a0a6ad; --line:#30343a; --accent:#5cc3a6;
            --high:#5cc3a6; --pot:#d9b75a; --rev:#9fa4e6; --warn:#e8846a; } }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background:var(--bg); color:var(--ink); }
  header { padding:18px 24px 8px; }
  h1 { margin:0 0 4px; font-size:22px; }
  .meta { color:var(--muted); font-size:13px; }
  .stale { color:var(--warn); font-weight:600; }
  nav { display:flex; gap:6px; flex-wrap:wrap; padding:8px 24px; position:sticky; top:0; background:var(--bg); border-bottom:1px solid var(--line); z-index:2; }
  nav button, .chip { border:1px solid var(--line); background:var(--card); color:var(--ink); border-radius:999px; padding:6px 12px; font:inherit; font-size:14px; cursor:pointer; }
  nav button.on, .chip.on { background:var(--accent); border-color:var(--accent); color:#fff; }
  .bar { display:flex; gap:8px; flex-wrap:wrap; align-items:center; padding:10px 24px; }
  .bar input[type=search] { flex:1 1 220px; padding:7px 10px; border:1px solid var(--line); border-radius:8px; background:var(--card); color:var(--ink); font:inherit; }
  .bar label { color:var(--muted); font-size:14px; display:flex; gap:4px; align-items:center; }
  main { padding:4px 24px 40px; max-width:1100px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px 14px; margin:8px 0; display:grid; grid-template-columns:54px 1fr auto; gap:12px; align-items:start; }
  .card.done { opacity:.55; }
  .score { font-weight:700; font-size:18px; text-align:center; border-radius:8px; padding:6px 0; color:#fff; }
  .c-HIGH { background:var(--high); } .c-POTENTIAL { background:var(--pot); } .c-NEEDS { background:var(--rev); }
  .title { font-weight:600; }
  .sub { color:var(--muted); font-size:13px; }
  .badge { display:inline-block; font-size:11px; font-weight:700; padding:1px 6px; border-radius:4px; margin-left:6px; vertical-align:2px; border:1px solid currentColor; }
  .b-new { color:var(--accent); } .b-tr { color:var(--rev); } .b-warn { color:var(--warn); } .b-ap { color:var(--high); }
  details { margin-top:4px; } summary { cursor:pointer; color:var(--muted); font-size:13px; }
  details ul { margin:4px 0 0 18px; padding:0; font-size:13px; color:var(--muted); }
  .acts { display:flex; flex-direction:column; gap:6px; min-width:150px; }
  .acts a, .acts button { text-align:center; text-decoration:none; border-radius:8px; padding:7px 10px; font:inherit; font-size:14px; cursor:pointer; border:1px solid var(--line); background:var(--card); color:var(--ink); }
  .acts a.go { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; }
  .empty { color:var(--muted); padding:30px 0; }
  table { border-collapse:collapse; width:100%; background:var(--card); border:1px solid var(--line); border-radius:10px; overflow:hidden; font-size:14px; }
  th, td { text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:top; }
  th { color:var(--muted); font-weight:600; }
  td a { color:var(--accent); }
  .note { color:var(--muted); font-size:13px; margin:10px 0; }
  @media (max-width:700px) { .card { grid-template-columns:44px 1fr; } .acts { grid-column:1 / -1; flex-direction:row; flex-wrap:wrap; } }
</style>
</head>
<body>
<header>
  <h1>Daily job search</h1>
  <div class="meta" id="meta"></div>
</header>
<nav id="tabs"></nav>
<div class="bar" id="filters">
  <input type="search" id="q" placeholder="Search title, company or location">
  <span id="regions"></span>
  <label><input type="checkbox" id="newonly"> New (48h) only</label>
  <label><input type="checkbox" id="showdone"> Show applied / hidden</label>
</div>
<main id="list"></main>
<script type="application/json" id="data">__DATA__</script>
<script>
(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("data").textContent);
  var KEY = "autoapply-dashboard-v1";
  var store = {};
  try { store = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { store = {}; }
  store.applied = store.applied || {}; store.hidden = store.hidden || {}; store.checked = store.checked || {};
  function save() { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} }
  var today = new Date().toISOString().slice(0, 10);

  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === "class") n.className = attrs[k]; else n.setAttribute(k, attrs[k]);
    });
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  function okUrl(u) { return typeof u === "string" && /^https?:\/\/[^\s]+$/i.test(u); }
  function link(u, text, cls) {
    if (!okUrl(u)) return el("span", { class: "sub" }, "no link");
    return el("a", { href: u, target: "_blank", rel: "noopener noreferrer", class: cls || "" }, text);
  }

  // header
  var meta = document.getElementById("meta");
  if (D.scan) {
    var t = new Date(D.scan.finished || D.scan.started);
    var hours = (Date.now() - t.getTime()) / 36e5;
    meta.appendChild(el("span", null, "Last full scan: " + t.toLocaleString() + " (" + D.scan.companies + " of " +
      D.total_companies + " companies, " + D.scan.status + ")"));
    if (D.scan.status !== "completed") meta.appendChild(el("span", { class: "stale" }, "  -  that scan did not finish: press Play again"));
    else if (hours > 26) meta.appendChild(el("span", { class: "stale" }, "  -  more than a day old: press the Play button to scan again"));
    if (D.latest && D.latest.id !== D.scan.id)
      meta.appendChild(el("div", null, "Newer partial re-scan: " + new Date(D.latest.started).toLocaleString() +
        " (" + D.latest.companies + " companies)"));
  } else {
    meta.appendChild(el("span", { class: "stale" }, "No full scan yet: press the Play button."));
  }
  meta.appendChild(el("div", null, "Page built " + new Date(D.generated).toLocaleString() +
    ". Buttons open the company's official job page; you apply there yourself."));

  var TABS = [
    ["HIGH MATCH", "High match"], ["POTENTIAL MATCH", "Potential"], ["NEEDS HUMAN REVIEW", "Review"],
    ["APPLIED", "Applied"], ["MANUAL", "Check manually"]];
  var REGIONS = [["all", "All places"], ["bengaluru", "Bengaluru"], ["india", "Other India"], ["abroad", "Abroad"]];
  var state = { tab: "HIGH MATCH", region: "all" };

  function count(tab) {
    if (tab === "MANUAL") return D.manual.length;
    if (tab === "APPLIED") return D.jobs.filter(function (j) { return store.applied[j.url]; }).length;
    return D.jobs.filter(function (j) { return j.cls === tab && !store.applied[j.url] && !store.hidden[j.url]; }).length;
  }
  function drawTabs() {
    var nav = document.getElementById("tabs"); nav.textContent = "";
    TABS.forEach(function (t) {
      var b = el("button", { class: state.tab === t[0] ? "on" : "" }, t[1] + " (" + count(t[0]) + ")");
      b.addEventListener("click", function () { state.tab = t[0]; draw(); });
      nav.appendChild(b);
    });
    var r = document.getElementById("regions"); r.textContent = "";
    REGIONS.forEach(function (x) {
      var b = el("button", { class: "chip" + (state.region === x[0] ? " on" : "") }, x[1]);
      b.addEventListener("click", function () { state.region = x[0]; draw(); });
      r.appendChild(b);
    });
    document.getElementById("filters").style.display = state.tab === "MANUAL" ? "none" : "flex";
  }

  function jobCard(j) {
    var applied = store.applied[j.url], hidden = store.hidden[j.url];
    var card = el("div", { class: "card" + (applied || hidden ? " done" : "") });
    card.appendChild(el("div", { class: "score c-" + j.cls.split(" ")[0] }, j.score === null ? "?" : j.score));
    var mid = el("div");
    var title = el("div", { class: "title" }, j.title);
    if (j.new) title.appendChild(el("span", { class: "badge b-new" }, "NEW"));
    if (j.tracker) title.appendChild(el("span", { class: "badge b-tr" }, "IN TRACKER"));
    if (applied) title.appendChild(el("span", { class: "badge b-ap" }, "APPLIED " + applied));
    if (j.warn) title.appendChild(el("span", { class: "badge b-warn", title: "The posting text had content the safety check flagged. Read it carefully." }, "CHECK POSTING"));
    mid.appendChild(title);
    mid.appendChild(el("div", { class: "sub" }, j.company + "  -  " + (j.location || "location not stated") + (j.posted ? "  -  posted " + j.posted : "")));
    if (j.reasons.length) {
      var det = el("details"); det.appendChild(el("summary", null, "Why this score"));
      var ul = el("ul"); j.reasons.forEach(function (r) { ul.appendChild(el("li", null, r)); });
      det.appendChild(ul); mid.appendChild(det);
    }
    card.appendChild(mid);
    var acts = el("div", { class: "acts" });
    acts.appendChild(link(j.url, "Open job page ↗", "go"));
    var ab = el("button", null, applied ? "Undo applied" : "Mark applied");
    ab.addEventListener("click", function () { if (applied) delete store.applied[j.url]; else store.applied[j.url] = today; save(); draw(); });
    acts.appendChild(ab);
    var hb = el("button", null, hidden ? "Unhide" : "Not interested");
    hb.addEventListener("click", function () { if (hidden) delete store.hidden[j.url]; else store.hidden[j.url] = today; save(); draw(); });
    acts.appendChild(hb);
    card.appendChild(acts);
    return card;
  }

  function drawJobs(list) {
    var q = document.getElementById("q").value.trim().toLowerCase();
    var newonly = document.getElementById("newonly").checked, showdone = document.getElementById("showdone").checked;
    var rows = D.jobs.filter(function (j) {
      if (state.tab === "APPLIED") { if (!store.applied[j.url]) return false; }
      else {
        if (j.cls !== state.tab) return false;
        if (!showdone && (store.applied[j.url] || store.hidden[j.url])) return false;
      }
      if (state.region !== "all" && j.region !== state.region) return false;
      if (newonly && !j.new) return false;
      if (q && (j.title + " " + j.company + " " + j.location).toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
    if (state.tab === "APPLIED") {
      list.appendChild(el("p", { class: "note" }, "Marks are saved in this browser only. Also record each application in the tracker (ask Claude: \"I applied to <company> <role>\")."));
      var dl = el("button", { class: "chip" }, "Download applied list (CSV)");
      dl.addEventListener("click", function () {
        var lines = [["date", "company", "title", "location", "url"]];
        rows.forEach(function (j) { lines.push([store.applied[j.url], j.company, j.title, j.location, j.url]); });
        var csv = lines.map(function (r) { return r.map(function (v) {
          v = String(v || ""); if (/^[=+\-@\t\r]/.test(v)) v = "'" + v;
          return '"' + v.replace(/"/g, '""') + '"'; }).join(","); }).join("\n");
        var a = el("a", { href: URL.createObjectURL(new Blob([csv], { type: "text/csv" })), download: "applied_" + today + ".csv" });
        document.body.appendChild(a); a.click(); a.remove();
      });
      list.appendChild(dl);
    }
    if (!rows.length) { list.appendChild(el("div", { class: "empty" }, "Nothing here with these filters.")); return; }
    rows.forEach(function (j) { list.appendChild(jobCard(j)); });
  }

  function drawManual(list) {
    list.appendChild(el("p", { class: "note" }, "These companies' sites can't be read automatically (no public job API, or the site refused automated access). Open each one, look for Bengaluru / India backend roles, then tick it."));
    var table = el("table"), head = el("tr");
    ["Company", "Why", "Link", "Checked"].forEach(function (h) { head.appendChild(el("th", null, h)); });
    table.appendChild(head);
    D.manual.forEach(function (m) {
      var tr = el("tr");
      var c = el("td", null, m.company);
      if (m.tier) c.appendChild(el("div", { class: "sub" }, m.tier + (m.priority ? ", " + m.priority : "")));
      tr.appendChild(c);
      var why = el("td", null, m.label); why.appendChild(el("div", { class: "sub" }, m.reason)); tr.appendChild(why);
      var l = el("td"); l.appendChild(link(m.url, "Open careers page ↗")); tr.appendChild(l);
      var td = el("td"), cb = el("input", { type: "checkbox" });
      cb.checked = store.checked[m.company] === today;
      cb.addEventListener("change", function () { if (cb.checked) store.checked[m.company] = today; else delete store.checked[m.company]; save(); draw(); });
      td.appendChild(cb);
      if (store.checked[m.company] && store.checked[m.company] !== today) td.appendChild(el("div", { class: "sub" }, "last " + store.checked[m.company]));
      tr.appendChild(td); table.appendChild(tr);
    });
    list.appendChild(table);
  }

  function draw() {
    drawTabs();
    var list = document.getElementById("list"); list.textContent = "";
    if (state.tab === "MANUAL") drawManual(list); else drawJobs(list);
  }
  ["q", "newonly", "showdone"].forEach(function (id) { document.getElementById(id).addEventListener("input", draw); });
  draw();
})();
</script>
</body>
</html>
"""
