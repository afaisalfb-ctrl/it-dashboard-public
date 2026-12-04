import os, json, pathlib, datetime, requests
from pathlib import Path

# --- load .env sama kayak send_jira_email_v2.py ---
env_path = Path.home() / ".hermes/profiles/data-analyst/.env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

JIRA_BASE = (os.getenv("JIRA_BASE","") or os.getenv("JIRA_URL","")).rstrip("/")
JIRA_EMAIL = os.getenv("JIRA_EMAIL","")
JIRA_TOKEN = os.getenv("JIRA_TOKEN","") or os.getenv("JIRA_API_TOKEN","")
WIB = datetime.timezone(datetime.timedelta(hours=7))
now = datetime.datetime.now(WIB)
today = now.strftime("%Y-%m-%d")

def fetch_jira(jql):
    # /rest/api/3/search/jql uses cursor pagination via nextPageToken;
    # startAt is ignored by this endpoint and would silently cap results at 100.
    issues, next_page_token = [], None
    while True:
        params = {"jql": jql, "maxResults": 100,
                  "fields": "summary,assignee,project,status,issuetype,parent,created,updated,duedate"}
        if next_page_token:
            params["nextPageToken"] = next_page_token
        r = requests.get(f"{JIRA_BASE}/rest/api/3/search/jql", auth=(JIRA_EMAIL, JIRA_TOKEN),
            params=params, timeout=30)
        r.raise_for_status()  # Never overwrite the report with a partial fetch.
        data = r.json()
        batch = data["issues"]
        issues.extend(batch)
        new_token = data.get("nextPageToken")
        if data.get("isLast") is True:
            break
        if not new_token or new_token == next_page_token:
            raise RuntimeError("Jira pagination incomplete or repeated cursor")
        next_page_token = new_token
    if len({issue['key'] for issue in issues}) != len(issues):
        raise RuntimeError("Duplicate Jira issue keys in paginated response")
    return issues

def map_status(s):
    s = (s or "").lower()
    if s in ("done", "closed", "selesai", "resolved"): return "Done"
    if s in ("to do", "open", "backlog", "to-do", "new"): return "To Do"
    return "In Progress"  # In Progress, In Review, In Development, dsb

# JQL = sama konsepnya kayak email: yang aktif + yang ke-update 30 hari terakhir
# biar Dashboard ga kosong + ga keisi tiket tahun lalu yang udah Done
jql = "project = SCRUM AND (status NOT IN (Done, Closed) OR updated >= -30d) ORDER BY updated DESC"
issues = fetch_jira(jql)
print(f"Jira real: {len(issues)} issues, JQL={jql}")

tasks = []
for iss in issues:
    f = iss.get("fields", {}) or {}
    ass = f.get("assignee") or {}
    st = (f.get("status") or {}).get("name", "")
    tasks.append({
        "id": iss.get("key"),
        "title": f.get("summary", ""),
        "assignee": ass.get("displayName", "Unassigned") if isinstance(ass, dict) else "Unassigned",
        "status": map_status(st),
        "jira_status": st,
        "issuetype": (f.get("issuetype") or {}).get("name", ""),
        "project": (f.get("project") or {}).get("key", "SCRUM"),
        "date": str(f.get("updated", ""))[:10] or today,
        "created_at": f.get("created", now.isoformat()),
        "updated_at": f.get("updated", now.isoformat()),
        "detail": f.get("summary", ""),
        "profile": "jira",
    })

# --- AI Agent tetap dari 9130, tapi PISAH, ga dicampur ke active_tasks ---
ai_agent_tasks, ai_team = [], []
try:
    r = requests.get("http://127.0.0.1:9130/api/team-status", timeout=5)
    teams = r.json().get("teams", [])
    for t in teams:
        ai_agent_tasks.append({"id": f"SCRUM-DAILY-{t.get('name','').upper()}-{today}",
            "title": f"{t.get('name','')} - {t.get('status','')}", "assignee": t.get("name",""),
            "status": map_status(t.get("status","")), "date": today,
            "created_at": now.isoformat(), "profile": t.get("profile",""),
            "live_status": t.get("status"), "counts": t.get("counts")})
        ai_team.append({"profile": t.get("profile"), "name": t.get("name"),
            "assignee": t.get("assignee"), "zone": t.get("zone"), "status": t.get("status"),
            "counts": t.get("counts")})
    print(f"9130 OK: {len(teams)} team -> ai_agent_tasks {len(ai_agent_tasks)}")
except Exception as e:
    print(f"9130 gagal ({e}), ai_agent_tasks dikosongin, Jira tetap ditulis")

todo = sum(1 for x in tasks if x["status"] == "To Do")
prog = sum(1 for x in tasks if x["status"] == "In Progress")
done = sum(1 for x in tasks if x["status"] == "Done")
data_out = {
    "updated_at": now.isoformat(), "tanggal": today,
    "source": "Jira real via rest/api/3/search/jql + Hermes 9130 AI Agent (pisah)",
    "dashboard": {"total": len(tasks), "todo": todo, "in_progress": prog, "done": done},
    "summary": {"total": len(tasks), "todo": todo, "in_progress": prog, "done": done},
    "active_tasks": tasks,
    "board": tasks,
    "report": tasks,
    "ai_team": ai_team,
    "ai_agent_tasks": ai_agent_tasks,
}

# Tulis ke 2 tempat: HERMES + DOWNLOADS (biar 5174 langsung ke-refresh)
outs = [Path("/Users/a.faisal/.hermes/team-office-web/it-dashboard-public/laporan.json")]  # DOWNLOADS = symlink ke file ini, biar cron ga kena TCC Downloads
for o in outs:
    tmp = o.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(data_out, ensure_ascii=False, indent=2))
    tmp.replace(o)  # atomic: browser gak pernah liat file setengah
    print(f"OK -> {o} | total {len(tasks)} | To Do {todo} | In Progress {prog} | Done {done}")
