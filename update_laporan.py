import json, re, subprocess, time
from datetime import datetime, timezone, timedelta, date

GATEWAY = "http://127.0.0.1:9130/api/team-status"
OUT = "laporan-scrum-9130.json"  # DIPISAH: jangan timpa laporan.json (230 Jira real)
WIB = timezone(timedelta(hours=7))

def parse_scrum(raw):
    # raw: {'id':'JIRA-SCRUM-138','title':'[SCRUM-138] Dev Apps',...}
    m = re.search(r"SCRUM-\d+", str(raw.get("title","")) + " " + str(raw.get("id","")))
    if not m: return None
    sid = m.group(0)
    title = re.sub(r"^\[SCRUM-\d+\]\s*", "", str(raw.get("title",""))).strip() or sid
    status_raw = str(raw.get("status","")).lower()
    status = "Done" if status_raw in ("done","completed","closed") else ("In Progress" if status_raw in ("in_progress","doing","in-progress") else "To Do" if status_raw in ("todo","to_do","ready","open","backlog") else status_raw.title() or "To Do")
    def to_date(ts):
        if not ts: return None
        try:
            return datetime.fromtimestamp(float(ts), tz=WIB).date()
        except: return None
    created = to_date(raw.get("created_at"))
    completed = to_date(raw.get("completed_at")) or to_date(raw.get("started_at"))
    d = completed or created or date.today()
    return {"id": sid, "title": title, "assignee": raw.get("assignee") or "unassigned",
            "status": status, "jira_status": status, "issuetype": "Task", "project": "SCRUM",
            "date": d.isoformat(), "created_at": created.isoformat() if created else None,
            "updated_at": completed.isoformat() if completed else d.isoformat(),
            "detail": title, "profile": "jira", "source": "gateway-9130-other_tasks"}

def main():
    data = None
    for _try in range(5):
        cp = subprocess.run(['curl','-s','--max-time','30',GATEWAY], capture_output=True, text=True)
        if cp.returncode == 0 and cp.stdout.strip():
            data = json.loads(cp.stdout)
            break
        time.sleep(2)
    if data is None:
        raise RuntimeError('Gagal fetch GATEWAY via curl 3x')
    today = datetime.now(WIB).date()
    all_tasks = []
    # 1. SUMBER UTAMA: other_tasks (ini yang isinya SCRUM semua)
    for raw in data.get("other_tasks", []):
        t = parse_scrum(raw)
        if t: all_tasks.append(t)
    # 2. Tambahan: teams[].tasks + recent_done (kalau ada SCRUM juga)
    for team in data.get("teams", []):
        for raw in list(team.get("tasks", []) or []) + list(team.get("recent_done", []) or []):
            t = parse_scrum(raw)
            if t: all_tasks.append(t)
    # dedup by id, keep last
    seen = {}
    for t in all_tasks: seen[t["id"]] = t
    all_tasks = sorted(seen.values(), key=lambda x: x["id"])
    # Daily / Weekly / Monthly dari sumber yang SAMA, cuma beda jendela tanggal
    def in_window(t, days):
        try: d = date.fromisoformat(t["date"])
        except: return False
        return (today - d).days <= days
    daily = [t for t in all_tasks if t["date"] == today.isoformat()]
    weekly = [t for t in all_tasks if in_window(t, 7)]
    monthly = [t for t in all_tasks if in_window(t, 30)]
    # Kalau daily kosong karena completed_at kosong, daily = yang status bukan Done + update hari ini
    # (tetap dari 9130, bukan file lama)
    out = {
        "source": "gateway-9130-other_tasks-live",
        "tanggal": today.isoformat(),
        "updated_at": datetime.now(WIB).isoformat(),
        "summary": {
            "total_scrum": len(all_tasks),
            "daily_count": len(daily),
            "weekly_count": len(weekly),
            "monthly_count": len(monthly),
            "done": len([t for t in all_tasks if t["status"]=="Done"]),
            "in_progress": len([t for t in all_tasks if t["status"]=="In Progress"]),
            "todo": len([t for t in all_tasks if t["status"]=="To Do"]),
        },
        "active_tasks": all_tasks,
        "daily_tasks": daily,
        "weekly_tasks": weekly,
        "monthly_tasks": monthly,
        "ai_agent_tasks": [{"profile": tm.get("profile"), "name": tm.get("name"), "status": tm.get("status"), "counts": tm.get("counts")} for tm in data.get("teams", [])],
        "board": [{"assignee": a, "tasks": [t for t in all_tasks if t["assignee"]==a]} for a in sorted(set(t["assignee"] for t in all_tasks))],
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f: json.dump(out, f, indent=2, ensure_ascii=False)
    import os; os.replace(tmp, OUT)
    print(f"OK total={len(all_tasks)} daily={len(daily)} weekly={len(weekly)} monthly={len(monthly)} source=9130-other_tasks")

if __name__ == "__main__":
    main()
