import json, pathlib, datetime, sqlite3, re
base = pathlib.Path('/Users/a.faisal/.hermes/team-office-web/it-dashboard-public')
profiles = {'jira-hunter':'Ina','data-analyst':'Jojo','visual-designer':'Ian','messenger':'Budi'}
pesan, seen = [], set()
def tambah(ts, agent, teks):
    teks = re.sub(r'\s+', ' ', teks or '').strip()
    if not teks: return
    kunci = (agent, teks[:60])
    if kunci in seen: return
    seen.add(kunci)
    if len(teks) > 600: teks = teks[:597].rstrip() + '...'
    dt = datetime.datetime.fromtimestamp(ts)
    pesan.append((ts, {'jam': dt.strftime('%H:%M'), 'tanggal': dt.strftime('%Y-%m-%d'),
                        'agent': agent, 'pesan': teks}))
# 1) Relay antar-agent dari state.db tiap profile
for profile, nama in profiles.items():
    db = pathlib.Path.home()/'.hermes/profiles'/profile/'state.db'
    try:
        con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
        sesi = con.execute("""SELECT session_id, timestamp, content FROM messages
            WHERE role='user' AND content LIKE '%Ini pesan dari%'""").fetchall()
        for sid, ts, content in sesi:
            m = re.search(r'Ini pesan dari (\w+):\s*===.*?===\s*(.*)', content, re.S)
            if m: tambah(ts - 1, m.group(1), m.group(2))
            rows = con.execute("""SELECT timestamp, content FROM messages
                WHERE session_id=? AND role='assistant' AND length(trim(content))>0
                ORDER BY timestamp DESC LIMIT 1""", (sid,)).fetchall()
            for rts, rcontent in rows: tambah(rts, nama, rcontent)
        con.close()
    except Exception as e:
        print('gagal baca', profile, e)
# 2) Komentar kanban dari agent saja
try:
    kdb = pathlib.Path.home()/'.hermes/kanban/boards/new-team/kanban.db'
    con = sqlite3.connect(f'file:{kdb}?mode=ro&immutable=1', uri=True)
    for ts, author, body in con.execute(
            "SELECT created_at, author, body FROM task_comments ORDER BY created_at"):
        if author in profiles: tambah(ts, profiles[author], body)
    con.close()
except Exception as e:
    print('gagal baca kanban', e)
pesan.sort(key=lambda x: x[0])
chat = [p for _, p in pesan][-50:]
(base/'chat_log.json').write_text(json.dumps({'chat': chat}, indent=2, ensure_ascii=False))
print(f'chat auto masuk: {len(chat)} pesan antar-agent, terakhir {chat[-1]["tanggal"]} {chat[-1]["jam"] if chat else "-"}')
