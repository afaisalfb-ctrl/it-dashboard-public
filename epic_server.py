import os, json, warnings, requests, subprocess, sys
warnings.filterwarnings("ignore")
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
for line in (Path.home()/".hermes/profiles/data-analyst/.env").read_text().splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k,v=line.split("=",1); os.environ.setdefault(k.strip(),v.strip().strip('"').strip("'"))
BASE=(os.getenv("JIRA_BASE","") or os.getenv("JIRA_URL","")).rstrip("/")
AUTH=(os.getenv("JIRA_EMAIL",""), os.getenv("JIRA_TOKEN","") or os.getenv("JIRA_API_TOKEN",""))
class H(BaseHTTPRequestHandler):
    def _send(self,code,obj):
        b=json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Headers","Content-Type")
        self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self._send(200,{})
    def do_GET(self): self._send(200,{"ok":True,"service":"epic_server"})
    def do_POST(self):
        try:
            body=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
            name=(body.get("name") or "").strip()
            if not name: return self._send(400,{"ok":False,"error":"Nama Epic kosong"})
            r=requests.post(f"{BASE}/rest/api/3/issue",auth=AUTH,timeout=30,json={"fields":{
                "project":{"key":"SCRUM"},"issuetype":{"name":"Epic"},"summary":name}})
            if r.status_code not in (200,201):
                return self._send(502,{"ok":False,"error":r.text[:300]})
            key=r.json()["key"]
            subprocess.run([sys.executable,str(Path.home()/".hermes/team-office-web/it-dashboard-public/update_proyek_real.py")],
                           capture_output=True,timeout=120)
            self._send(201,{"ok":True,"key":key,"name":name,"url":f"{BASE}/browse/{key}"})
        except Exception as e:
            self._send(500,{"ok":False,"error":str(e)})
    def log_message(self,*a): print(a[0]%a[1:] if len(a)>1 else a)
print("epic_server jalan di http://127.0.0.1:5180")
HTTPServer(("127.0.0.1",5180),H).serve_forever()
