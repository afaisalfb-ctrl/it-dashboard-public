import json, pathlib, urllib.request, datetime, subprocess, re
base = pathlib.Path("/Users/a.faisal/.hermes/team-office-web/it-dashboard-public")
out = base / "laporan.json"
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7)))
today = now.strftime("%Y-%m-%d")
URL = "http://127.0.0.1:9130/api/team-status"
MAP = {
  "jira-hunter": ("Ina", "Cek data Jira hari ini"),
  "data-analyst": ("Jojo", "Setujui hasil analisa kebutuhan"),
  "visual-designer": ("Ian", "Mapping assignee Jira ke agen Design"),
  "messenger": ("Budi", "Review hasil development hari ini"),
  "default": ("Faisal", "Review 59 issue SCRUM - DAILY - HARI INI"),
}
def norm(s):
    s = str(s or "").lower()
    if s in ("working","running","review") or "progress" in s: return "In Progress"
    if s in ("done","complete","completed","selesai"): return "Done"
    return "To Do"
# === LOCK 27nov: task yang udah Done di file lama, jangan pernah diturunin lagi ===
_locked_done = set()
try:
    _old_lock = json.loads(out.read_text())
    for _x in (_old_lock.get("active_tasks") or []):
        if _x.get("status") == "Done":
            _locked_done.add(str(_x.get("id")))
except Exception:
    pass
print(f"locked Done: {len(_locked_done)} -> {sorted(_locked_done)}")
teams = []
try:
    with urllib.request.urlopen(URL, timeout=5) as r:
        teams = json.loads(r.read()).get("teams", [])
    print(f"9130 OK: {len(teams)} team")
except Exception as e:
    print(f"9130 gagal ({e}), BATAL - laporan.json tidak ditulis biar data lama aman")
    import sys; sys.exit(2)
tasks = []
_old_scrum = {}
try:
    _old = json.loads(out.read_text())
    for _x in (_old.get("active_tasks") or []):
        if str(_x.get("id","")).startswith("SCRUM-DAILY-"):
            _old_scrum[_x["id"]] = _x
except Exception:
    pass
if not teams and _old_scrum:
    print(f"9130 gagal, pakai SCRUM lama: {len(_old_scrum)}")
    tasks = list(_old_scrum.values())
# PER-HARI: bawa history SCRUM-DAILY-* hari lama, cuma kalo 9130 OK (kalo gagal, tasks udah diisi di atas)
for _hid, _ht in (_old_scrum.items() if teams else []):
    if not _hid.endswith(f"-{today}"):
        tasks.append(_ht)
        print(f"HISTORY: dipertahankan {_hid} - {_ht.get('status')}")
for profile, (name, default_title) in MAP.items():
    if f"SCRUM-DAILY-{name.upper()}-{today}" in _old_scrum and not teams:
        continue
    t = next((x for x in teams if x.get("profile")==profile), {}) or {}
    status = norm(t.get("status"))
    title = default_title
    for d in (t.get("recent_done") or []):
        if today in str(d.get("title","")):
            title = d["title"].replace(f" [{today}]","").replace(f"[{today}]","").strip()
            status = "Done"
            break
    _sid = f"SCRUM-DAILY-{name.upper()}-{today}"  # PER-HARI: key beda tiap hari, history kemarin aman
    if _sid in _locked_done:
        status = "Done"
        print(f"LOCK: {_sid} tetap Done (tidak diturunin)")
    tasks.append({"id": _sid,"title": f"{title} [{today}]","assignee": name,"status": status,"date": today,"created_at": f"{today}T10:30:00+07:00","detail": title,"profile": profile,"live_status": t.get("status"),"counts": t.get("counts")})
# === FIX: jangan buang tugas Hermes (id t_*) yang udah ada di laporan.json lama ===
hermes_old = []
if out.exists():
    try:
        old = json.loads(out.read_text())
        for x in (old.get("active_tasks") or []):
            if True:  # FIX: selamatkan SEMUA task lama (SCRUM-xxx + t_*), bukan cuma t_*
                hermes_old.append(x)  # LOCK: t_* diambil mentah dari file lama, status Done-nya dipertahankan
    except Exception as e:
        print("baca lama gagal:", e)
print(f"hermes dipertahankan: {len(hermes_old)}")
all_tasks = hermes_old + tasks
# === DEDUP BY TITLE: SCRUM-DAILY-INA dan SCRUM-DAILY-INA-2026-11-28 itu task yang sama ===
import re as _re
def _norm_title(x):
    s = str(x.get("title") or "").lower().strip()
    s = _re.sub(r"\s*\[\d{4}-\d{2}-\d{2}\]\s*$", "", s)
    s = _re.sub(r"\s+", " ", s)
    return s
_prio = {"Done": 2, "In Progress": 1, "To Do": 0}
_best = {}
for _x in all_tasks:
    # FIX DEDUP: SCRUM-DAILY dedup by title, SCRUM-xxx / t_* dedup by id biar judul sama tidak kegabung
    _k = _norm_title(_x) if str(_x.get("id","")).startswith("SCRUM-DAILY-") else ("ID:" + str(_x.get("id")))
    if _k not in _best:
        _best[_k] = _x
    else:
        _cur = _best[_k]
        # Menang: status lebih tinggi (Done > In Progress > To Do), lalu ID yang ada tanggalnya
        if _prio.get(_x.get("status"), 0) > _prio.get(_cur.get("status"), 0):
            _best[_k] = _x
        elif _prio.get(_x.get("status"), 0) == _prio.get(_cur.get("status"), 0) and _x.get("id","").endswith(f"-{today}"):
            _best[_k] = _x
all_tasks = list(_best.values())
print(f"DEDUP: {len(hermes_old + tasks)} -> {len(all_tasks)} by title")
_old_total = len(json.loads(out.read_text()).get("active_tasks", [])) if out.exists() else 0
if _old_total > 10 and len(all_tasks) < _old_total * 0.8:
    print(f"GUARD: total baru {len(all_tasks)} < 80% dari lama {_old_total}, BATAL biar tidak kehapus")
    import sys; sys.exit(3)
summary = {"total": len(all_tasks), "todo": sum(1 for x in all_tasks if x["status"]=="To Do"), "in_progress": sum(1 for x in all_tasks if x["status"]=="In Progress"), "done": sum(1 for x in all_tasks if x["status"]=="Done")}
data_out = {"source": "AI Agent - Auto dari 127.0.0.1:9130/api/team-status + Hermes kanban (merge, bukan replace)", "tanggal": today, "updated_at": now.isoformat(), "summary": summary, "active_tasks": all_tasks, "board": [{k: x[k] for k in ("id","title","assignee","status","date","created_at") if k in x} for x in all_tasks]}
try:
    out.chmod(0o644)
except Exception:
    pass
out.write_text(json.dumps(data_out, ensure_ascii=False, indent=2))
try:
    out.chmod(0o644)
except Exception:
    pass
print(f"OK {today} - total {summary['total']} | To Do {summary['todo']} | In Progress {summary['in_progress']} | Done {summary['done']}")
for x in all_tasks: print(f"  - {x['id']}: {x['status']} - {x['title'][:60]}")

# === AUTO: regenerate weekly/monthly setelah laporan.json ditulis ===
try:
    import subprocess as _sp, sys as _sys, pathlib as _pl
    _r = _sp.run([_sys.executable, str(_pl.Path(__file__).parent / "aggregate_weekly_monthly.py")], capture_output=True, text=True)
    print("--- AUTO weekly/monthly ---")
    print(_r.stdout.strip())
    if _r.stderr.strip():
        print("AUTO weekly/monthly stderr:", _r.stderr.strip()[:500])
except Exception as _e:
    print(f"AUTO weekly/monthly gagal (laporan.json tetap tersimpan): {_e}")
