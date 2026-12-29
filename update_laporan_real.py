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
                  "fields": "summary,assignee,project,status,issuetype,parent,created,updated,duedate,customfield_10020"}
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
jql = 'project = SCRUM AND Sprint = "SCRUM Sprint 7" ORDER BY updated DESC'
issues = fetch_jira(jql)
print(f"Jira real: {len(issues)} issues, JQL={jql}")

tasks = []
for iss in issues:
    f = iss.get("fields", {}) or {}
    ass = f.get("assignee") or {}
    st = (f.get("status") or {}).get("name", "")
    _sprints = f.get("customfield_10020") or []
    _sprint_name = ""
    if isinstance(_sprints, list) and _sprints:
        _sprint_name = (_sprints[-1].get("name","") if isinstance(_sprints[-1], dict) else "")
    tasks.append({
        "sprint": _sprint_name,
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

# --- AI Agent LANGSUNG dari Jira, TANPA 9130 ---
from collections import Counter, defaultdict
ai_team, ai_agent_tasks = [], []
by_user = defaultdict(list)
for it in issues:
    by_user[(it.get("fields",{}).get("assignee") or {}).get("displayName","-")].append(it)
for name, lst in sorted(by_user.items()):
    c = Counter()
    for it in lst:
        st = (it.get("fields",{}).get("status") or {}).get("name","")
        c[st]+=1
    total=len(lst); done=c.get("Done",0)
    ai_team.append({"profile":"jira","name":name,"total":total,"done":done,"todo":c.get("To Do",0),"in_progress":c.get("In Progress",0),"ringkasan": f"{name} - Jira {today}: {total} issue, {done} Done ({(done/total*100 if total else 0):.1f}%). Data Jira real langsung, tanpa 9130."})
    for it in lst[:5]:
        f=it.get("fields",{})
        ai_agent_tasks.append({"id":it.get("key"),"agent":name,"kegiatan":f.get("summary",""),"status":(f.get("status") or {}).get("name",""),"tanggal":today,"detail":f.get("summary",""),"profile":"jira"})
print(f"Jira-direct AI team: {len(ai_team)} assignee -> ai_agent_tasks {len(ai_agent_tasks)}")
todo = sum(1 for x in tasks if x.get("status")=="To Do")
prog = sum(1 for x in tasks if x.get("status")=="In Progress")
done = sum(1 for x in tasks if x.get("status")=="Done")
data_out = {
    "updated_at": now.isoformat(),
    "tanggal": today,
    "source": "Jira real via rest/api/3/search/jql - AI Agent langsung dari Jira, tanpa 9130",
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

# --- OPSI C: Weekly/Monthly REAL dari Jira (bukan copy Daily) ---
def build_tasks(issues):
    out = []
    for iss in issues:
        f = iss.get("fields", {}) or {}
        ass = f.get("assignee") or {}
        st = (f.get("status") or {}).get("name", "")
        _sprints = f.get("customfield_10020") or []
        _sprint_name = ""
        if isinstance(_sprints, list) and _sprints:
            _sprint_name = (_sprints[-1].get("name","") if isinstance(_sprints[-1], dict) else "")
        out.append({
            "sprint": _sprint_name, "id": iss.get("key"), "title": f.get("summary", ""),
            "assignee": ass.get("displayName", "Unassigned") if isinstance(ass, dict) else "Unassigned",
            "status": map_status(st), "jira_status": st,
            "issuetype": (f.get("issuetype") or {}).get("name", ""),
            "project": (f.get("project") or {}).get("key", "SCRUM"),
            "date": str(f.get("updated", ""))[:10] or today,
            "created_at": f.get("created", now.isoformat()),
            "updated_at": f.get("updated", now.isoformat()),
            "detail": f.get("summary", ""), "profile": "jira",
        })
    return out
def write_period(fname, jql_period, periode_label):
    iss = fetch_jira(jql_period)
    tks = build_tasks(iss)
    todo_p = sum(1 for x in tks if x["status"] == "To Do")
    prog_p = sum(1 for x in tks if x["status"] == "In Progress")
    done_p = sum(1 for x in tks if x["status"] == "Done")
    d = {"updated_at": now.isoformat(), "tanggal": today, "_periode": periode_label,
        "_source": f"Jira real via {jql_period}",
        "source": f"Jira real via rest/api/3/search/jql - {periode_label}",
        "dashboard": {"total": len(tks), "todo": todo_p, "in_progress": prog_p, "done": done_p},
        "summary": {"total": len(tks), "todo": todo_p, "in_progress": prog_p, "done": done_p},
        "active_tasks": tks, "board": tks, "report": tks,
        "ai_team": ai_team, "ai_agent_tasks": ai_agent_tasks}
    o = Path(f"/Users/a.faisal/.hermes/team-office-web/it-dashboard-public/{fname}")
    tmp = o.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2))
    tmp.replace(o)
    print(f"OK {periode_label} -> total {len(tks)} | To Do {todo_p} | In Progress {prog_p} | Done {done_p}")
write_period("laporan-weekly.json", 'project = SCRUM AND updated >= -7d ORDER BY updated DESC', "WEEKLY - 7 hari terakhir (semua sprint, real Jira)")
write_period("laporan-monthly.json", 'project = SCRUM AND updated >= -30d ORDER BY updated DESC', "MONTHLY - 30 hari terakhir (semua sprint, real Jira)")
