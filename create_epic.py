import os, sys, requests, warnings
warnings.filterwarnings("ignore")
from pathlib import Path
for line in (Path.home()/".hermes/profiles/data-analyst/.env").read_text().splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k,v=line.split("=",1); os.environ.setdefault(k.strip(),v.strip().strip('"').strip("'"))
BASE=(os.getenv("JIRA_BASE","") or os.getenv("JIRA_URL","")).rstrip("/")
AUTH=(os.getenv("JIRA_EMAIL",""), os.getenv("JIRA_TOKEN","") or os.getenv("JIRA_API_TOKEN",""))
judul=" ".join(sys.argv[1:]).strip()
if not judul: sys.exit('Pakai: python3 create_epic.py "Judul Epic"')
r=requests.post(f"{BASE}/rest/api/3/issue",auth=AUTH,timeout=30,json={"fields":{
    "project":{"key":"SCRUM"},"issuetype":{"name":"Epic"},"summary":judul}})
print("HTTP",r.status_code)
if r.status_code in (200,201):
    key=r.json()["key"]
    print("EPIC KEBIKIN:",key,"|",judul)
    print(f"{BASE}/browse/{key}")
else:
    print(r.text[:500])
