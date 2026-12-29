import json, pathlib
src = pathlib.Path("/Users/a.faisal/.hermes/team-office-web/it-dashboard-public/laporan.json")
dst = pathlib.Path("/Users/a.faisal/kantor-ai-template-main/src/laporan.json")
data = json.loads(src.read_text())
d = data.get("dashboard", data.get("summary", {}))
total, todo, prog, done = d.get("total",0), d.get("todo",0), d.get("in_progress",0), d.get("done",0)
tgl = data.get("tanggal","")
pct = f"{done*100//total if total else 0}%"
cur = json.loads(dst.read_text())
for agent, v in cur.items():
    if not isinstance(v, dict): continue
    for a in v.get("angka", []):
        if a.get("label")=="Total issue": a["nilai"]=f"{total} issue"
        if a.get("label")=="Done": a["nilai"]=f"{done} issue ({done*100/total:.1f}%)" if agent=="faisal" else f"{done} issue"
        if a.get("label")=="To Do": a["nilai"]=f"{todo} issue"
        if a.get("label")=="In Progress": a["nilai"]=f"{prog} issue"
        if a.get("label")=="Data Jira": a["nilai"]="Live dari 5174"
    if agent=="budi":
        v["ringkasan"]=f"PM - Jira {tgl}: {total} issue SCRUM, {done} Done, {todo} To Do, {prog} In Progress."
        v["menunggu"]=[f"Review {total} issue SCRUM - Harian"]
    if agent=="faisal":
        v["ringkasan"]=f"Head PMO - Jira {tgl}: {total} issue, {done} Done ({done*100/total:.1f}%). Data Jira real dari 5174."
        v["menunggu"]=[f"Status: working - update {tgl}"]
dst.write_text(json.dumps(cur, indent=2, ensure_ascii=False))
print(f"SYNC 5173 OK - {total} / {done} / {todo} / {prog} - {tgl}")
