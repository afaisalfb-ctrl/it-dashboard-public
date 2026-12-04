import json, sys, pathlib, datetime
agent = sys.argv[1] if len(sys.argv)>1 else "Faisal"
kegiatan = sys.argv[2] if len(sys.argv)>2 else "Sedang bekerja"
status = sys.argv[3] if len(sys.argv)>3 else "In Progress"
tanggal = datetime.date.today().isoformat()
files = [
  pathlib.Path("/Users/a.faisal/.hermes/team-office-web/it-dashboard-public/ai_agent_activities.json"),
  pathlib.Path("/Users/a.faisal/kantor-ai-template-main/public/ai_agent_activities.json"),
  pathlib.Path("/Users/a.faisal/kantor-ai-template-main/src/ai_agent_activities.json"),
]
data = json.loads(files[1].read_text()) if files[1].exists() else {"activities":[]}
acts = data.get("activities", [])
found=False
for a in acts:
    if a["agent"]==agent and a["tanggal"]==tanggal:
        a["kegiatan"]=kegiatan; a["status"]=status; found=True
if not found:
    acts.append({"tanggal":tanggal,"agent":agent,"kegiatan":kegiatan,"status":status})
data["updated_at"]=datetime.datetime.now().isoformat()
data["source"]="5173 - AI Agent live status"
for f in files:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, indent=2, ensure_ascii=False))
print(f"OK {agent} | {tanggal} | {kegiatan} | {status}")
