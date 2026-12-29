import json, pathlib, datetime, subprocess, urllib.request, sys
base = pathlib.Path(__file__).parent
app = pathlib.Path("/Users/a.faisal/kantor-ai-template-main")
WIB = datetime.timezone(datetime.timedelta(hours=7))
now = datetime.datetime.now(WIB); today = now.strftime("%Y-%m-%d"); jam = now.strftime("%H:%M:%S")
acts = []
def add(agent, kegiatan, status, hasil, bukti):
    acts.append({"tanggal":today,"agent":agent,"kegiatan":kegiatan,"status":status,
                 "hasil":hasil,"bukti":bukti,"jam":jam})
    print(f"{agent}: {status} - {hasil} | {bukti}")
def run(script):
    r = subprocess.run([sys.executable, str(base/script)], capture_output=True, text=True, timeout=120)
    lines=[l for l in (r.stdout+r.stderr).splitlines() if ("OK" in l or "Jira real" in l or "chat auto" in l) and "warn" not in l.lower()]
    return r.returncode, lines[-1:] or [""]

# INA - ambil Jira real
rc, out = run("update_laporan_real.py")
try:
    d = json.loads((base/"laporan.json").read_text())
    tasks = d.get("active_tasks",[])
    s = d.get("dashboard") or d.get("summary") or {}
    total = s.get("total") or len(tasks)
    fresh = d.get("tanggal")==today
except Exception as e:
    d, tasks, s, total, fresh = {}, [], {}, 0, False
ina_ok = fresh and total>0 and len(tasks)>0  # fetch oleh com.faisal.jirafetch
add("Ina","Ambil data dari Jira","Done" if ina_ok else "Blocked",
    f"{total} issue SCRUM Sprint 7" if ina_ok else "Fetch Jira gagal",
    out[0] if out else f"rc={rc}")

# JOJO - validasi hitung ulang
done=sum(1 for t in tasks if t.get("status")=="Done")
todo=sum(1 for t in tasks if t.get("status") in ("To Do","Open","Backlog"))
prog=len(tasks)-done-todo
cocok = ina_ok and done==s.get("done",done) and todo==s.get("todo",todo) and prog==s.get("in_progress",prog)
add("Jojo","Olah data dan validasi","Done" if cocok else "Blocked",
    f"{done} Done / {prog} In Progress / {todo} To Do dari {len(tasks)}",
    "Hitung ulang active_tasks cocok dashboard" if cocok else f"Tidak cocok dashboard={s}")

# IAN - sync + cek 5173 hidup
rc2, out2 = run("sync_5173.py")
http_ok=False; http_info=""
try:
    with urllib.request.urlopen("http://127.0.0.1:5173/laporan.json", timeout=5) as r:
        http_ok = r.status==200; http_info=f"HTTP {r.status} {len(r.read())} byte"
except Exception as e: http_info=str(e)
ian_ok = cocok and rc2==0 and http_ok
add("Ian","Bikin dashboard","Done" if ian_ok else "Blocked",
    "Dashboard 5173 ter-update" if ian_ok else "Sync/5173 gagal",
    f"{out2[0] if out2 else ''} | {http_info}")

# BUDI - notifikasi issue terbuka
rc3, out3 = run("chat_auto.py")
open_n = todo+prog
budi_ok = ian_ok and rc3==0
add("Budi","Komunikasi dan notifikasi","Done" if budi_ok else "Blocked",
    f"Notif {open_n} issue terbuka ke chat team" if budi_ok else "Notif gagal",
    out3[0] if out3 else f"rc={rc3}")

# FAISAL - antrian review asli, tidak pernah di-Done-kan script
antri=[f"{t.get('id')} {t.get('title','')[:50]}" for t in tasks if t.get("status")=="In Progress"]
old={}
try:
    for a in json.loads((base/"ai_agent_activities.json").read_text()).get("activities",[]):
        if a["agent"]=="Faisal" and a.get("tanggal")==today: old=a
except: pass
add("Faisal","Review dan approve", old.get("status","To Do"),
    f"{len(antri)} issue In Progress nunggu review" if antri else "Tidak ada antrian review",
    "; ".join(antri[:3]) or "-")

payload={"updated_at":now.isoformat(),"activities":acts}
for dst in [base/"ai_agent_activities.json", app/"public/ai_agent_activities.json", app/"src/ai_agent_activities.json"]:
    try: dst.write_text(json.dumps(payload,indent=2,ensure_ascii=False))
    except Exception as e: print("gagal tulis",dst,e)
print("TEAM LIVE OK" if all(a["status"] in ("Done","To Do") for a in acts) else "TEAM LIVE ADA BLOCKED")
