# Catatan Script Terkunci & Jadwal Team Agent

Terakhir dibereskan: 2026-12-18

## Jadwal utama
- launchd: com.faisal.teamagent
- Jalan: Senin-Jumat jam 11:00 (Mac harus nyala; kalau sleep, jalan saat bangun)
- Plist: ~/Library/LaunchAgents/com.faisal.teamagent.plist
- Log: team_agent.log (di folder ini)

## Script yang DIKUNCI (uchg, read-only 444)
- team_agent_live.py      (orkestrator)
- update_laporan_real.py  (narik Jira real)
- sync_5173.py            (sync dashboard 5173)
- chat_auto.py            (chat auto)

Data TETAP bisa update walau script terkunci:
laporan.json, ai_agent_activities.json, team_agent.log

## Cara edit script terkunci
1. Buka kunci:
   chflags nouchg NAMA_SCRIPT.py && chmod 644 NAMA_SCRIPT.py
2. Edit seperti biasa.
3. Kunci lagi:
   chmod 444 NAMA_SCRIPT.py && chflags uchg NAMA_SCRIPT.py
4. Cek: ls -lO NAMA_SCRIPT.py   (harus ada flag uchg)

## Cek status & tes manual
- launchctl list | grep teamagent        (exit code 0 = sehat)
- launchctl kickstart gui/$(id -u)/com.faisal.teamagent   (run paksa)
- tail -6 team_agent.log                 (harus TEAM LIVE OK)

## Job rusak yang dimatikan 2026-12-18
- com.ai.orchestrator -> plist di-rename .DISABLED (orchestrator.py hilang)
- com.ai.snapshot     -> plist di-rename .DISABLED (ai_history_snapshot.py hilang)
- Hermes "Auto sync Team AI board" (8b3ce8375272) di-PAUSE,
  karena team-office-web/server.py hilang. Error tiap 1 menit, 6105 run.
  Resume kalau server.py balik:
  HERMES_HOME=/Users/a.faisal/.hermes/profiles/data-analyst hermes cron resume 8b3ce8375272

## Kalau timeout lagi
Pernah timeout 120 detik di update_laporan_real.py padahal run langsung
cuma ~4 detik (Jira/jaringan sesaat, atau tabrakan cron update_all.sh
tiap 15 menit). Kalau berulang: buka kunci team_agent_live.py,
naikkan timeout=120 jadi 300, kunci lagi.

## Update 2026-12-29: token Jira dipisah dari agent
- Token baru hanya di ~/.config/jirareport/env (600), TIDAK di .env agent
- Fetcher: launchd com.faisal.jirafetch, tiap 15 menit, log ~/.config/jirareport/fetch.log
- update_laporan_real.py tidak diubah (setdefault: env proses menang atas .env)
- team_agent_live.py: ina_ok cukup data segar hari ini, fetch bukan tugasnya lagi
