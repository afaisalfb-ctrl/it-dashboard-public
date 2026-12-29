import json, re, subprocess, time, os
from datetime import datetime, timezone, timedelta, date
GATEWAY="DISABLED - pakai laporan.json Sprint 7"
WIB=timezone(timedelta(hours=7))
def parse(raw):
    m=re.search(r"SCRUM-\d+", str(raw.get("title",""))+" "+str(raw.get("id","")))
    if not m: return None
    title=re.sub(r"^\[SCRUM-\d+\]\s*","",str(raw.get("title",""))).strip()
    st=str(raw.get("status","")).lower()
    status="Done" if st in ("done","completed","closed") else "To Do"
    def td(ts):
        try: return datetime.fromtimestamp(float(ts),tz=WIB).date()
        except: return None
    d=td(raw.get("completed_at")) or td(raw.get("created_at")) or date.today()
    return {"id":m.group(0),"title":title,"assignee":raw.get("assignee") or "unassigned","status":status,"date":d}
data = None
for _try in range(5):
    cp = subprocess.run(['curl','-s','--max-time','30',GATEWAY], capture_output=True, text=True)
    if cp.returncode == 0 and cp.stdout.strip():
        data = json.loads(cp.stdout)
        break
    time.sleep(2)
if data is None: raise RuntimeError('Gagal fetch GATEWAY via curl 3x')
today=datetime.now(WIB).date()
seen={}
for raw in data.get("other_tasks",[]):
    t=parse(raw)
    if t: seen[t["id"]]=t
tasks=list(seen.values())
def build(days,label):
    out={"_periode":label,"_total_daily":len(tasks),"_generated_at":datetime.now(WIB).isoformat(),"_total_filtered":0}
    filt=[t for t in tasks if (today-t["date"]).days<=days]
    out["_total_filtered"]=len(filt)
    by={}
    for t in filt: by.setdefault(t["assignee"],{"ringkasan":t["assignee"],"menunggu":[],"selesai":[]})
    for t in filt:
        txt=f"{t['id']} {t['title']}"
        by[t["assignee"]]["selesai" if t["status"]=="Done" else "menunggu"].append(txt)
    out.update(by); return out
os.makedirs("weekly",exist_ok=True); os.makedirs("monthly",exist_ok=True)
with open("weekly/laporan-weekly.json.tmp","w") as f: json.dump(build(7,"WEEKLY - 7 hari terakhir"),f,indent=2,ensure_ascii=False)
import os; os.replace("weekly/laporan-weekly.json.tmp","weekly/laporan-weekly.json")
with open("monthly/laporan-monthly.json.tmp","w") as f: json.dump(build(30,"MONTHLY - 30 hari terakhir"),f,indent=2,ensure_ascii=False)
import os; os.replace("monthly/laporan-monthly.json.tmp","monthly/laporan-monthly.json")
print(f"OK weekly+monthly dari 9130 total={len(tasks)}")
