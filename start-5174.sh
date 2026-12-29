#!/bin/bash
cd ~/.hermes/team-office-web/it-dashboard-public
exec python3 -m http.server 5174 --bind 127.0.0.1
