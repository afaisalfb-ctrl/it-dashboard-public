import json, urllib.request, copy
from datetime import datetime, timezone, timedelta

BASE = "laporan.GOOD-59-5.json"
OUT = "laporan-scrum-9130.json"
WIB = timezone(timedelta(hours=7))

base = json.load(open(BASE))
out = copy.deepcopy(base)

try:
    with urllib.request.urlopen("http://127.0.0.1:9130/api/team-status", timeout=5) as r:
        team = json.load(r)
    daily = []
    for t in team.get("teams", []):
        for task in t.get("tasks", []):
            daily.append({
                "id": task.get("id"),
                "title": task.get("title"),
                "assignee": task.get("assignee"),
                "status": task.get("status"),
                "date": datetime.now(WIB).strftime("%Y-%m-%d"),
                "created_at": datetime.now(WIB).isoformat(),
                "detail": task.get("title"),
                "profile": t.get("profile"),
            })
    seen = {x.get("id") for x in out.get("active_tasks", [])}
    added = 0
    AI_NAMES = {"Ina", "Jojo", "Ian", "Budi", "Faisal"}
    for d in daily:
        if d.get("assignee") in AI_NAMES:
            continue  # tugas AI, jangan masuk ke Jira asli
        if d["id"] not in seen:
            out["active_tasks"].append(d)
            seen.add(d["id"])
            added += 1
    print(f"MERGED: +{added} daily, total Jira: {len(out['active_tasks'])}, AI: {len(out.get('ai_agent_tasks', []))}")
except Exception as e:
    print(f"9130 gagal ({e}), pakai base saja. Jira: {len(out['active_tasks'])}, AI: {len(out.get('ai_agent_tasks', []))}")

out["updated_at"] = datetime.now(WIB).isoformat()
out["source"] = "gabungan 5173 Jira + 5174 AI Agent"
json.dump(out, open(OUT, "w"), indent=2, ensure_ascii=False)
print("OK ->", OUT)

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
