import json, pathlib, datetime

def chat(agent, pesan):
    pp = pathlib.Path('/Users/a.faisal/.hermes/team-office-web/it-dashboard-public/chat_log.json')
    try:
        dd = json.loads(pp.read_text())
    except:
        dd = {'chat': []}
    dd['chat'].append({'jam': datetime.datetime.now().strftime('%H:%M'), 'tanggal': datetime.datetime.now().strftime('%Y-%m-%d'), 'agent': agent, 'pesan': pesan})
    dd['chat'] = dd['chat'][-50:]
    pp.write_text(json.dumps(dd, indent=2, ensure_ascii=False))
base = pathlib.Path.home() / ".hermes/team-office-web/it-dashboard-public"
lap = base / "laporan.json"
ai = base / "ai_agent_activities.json"
today = datetime.date.today().isoformat()

# baca laporan Jira
try:
    d = json.loads(lap.read_text())
except Exception as e:
    print("GAGAL baca laporan.json:", e); raise SystemExit(1)

tanggal = d.get("tanggal") or ""
total = 0
try:
    total = d.get("dashboard", {}).get("total", 0) or len(d.get("active_tasks", [])) or 0
except: total = 0

jira_ok = (tanggal == today and total > 0)

# baca status lama biar Faisal yg udah Done gak ketimpa
old = {}
old_tanggal = ""
try:
    old_d = json.loads(ai.read_text())
    for a in old_d.get("activities", []):
        old[a["agent"]] = a["status"]
        if a["agent"] == "Faisal":
            old_tanggal = a.get("tanggal", "")
except: pass

def status(agent, auto):
    # Faisal: jangan pernah turunin Done -> To Do (manual approve)
    if agent == "Faisal" and old.get("Faisal") == "Done" and old_tanggal == today:
        return "Done"
    return auto

acts = [
    {"tanggal": today, "agent": "Ina", "kegiatan": "Ambil data dari Jira", "status": status("Ina", "Done" if jira_ok else "In Progress")},
    {"tanggal": today, "agent": "Jojo", "kegiatan": "Olah data dan validasi", "status": status("Jojo", "Done" if jira_ok else "To Do")},
    {"tanggal": today, "agent": "Ian", "kegiatan": "Bikin dashboard", "status": status("Ian", "Done" if jira_ok else "In Progress")},
    {"tanggal": today, "agent": "Budi", "kegiatan": "Komunikasi dan notifikasi", "status": status("Budi", "In Progress" if jira_ok else "To Do")},
    {"tanggal": today, "agent": "Faisal", "kegiatan": "Review dan approve", "status": status("Faisal", old.get("Faisal", "To Do") if old_tanggal == today else "To Do")},
]
ai.write_text(json.dumps({"updated_at": d.get("updated_at"), "activities": acts}, indent=2))
print(f"AUTO-SYNC OK | jira_ok={jira_ok} tanggal={tanggal} total={total} | " + " | ".join(f"{a['agent']}:{a['status']}" for a in acts))
