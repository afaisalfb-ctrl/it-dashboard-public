#!/bin/bash
set -a; source ~/.hermes/profiles/data-analyst/.env; set +a
python3 ~/.hermes/profiles/data-analyst/scripts/jira_daily_dashboard.py
python3 ~/.hermes/profiles/data-analyst/scripts/sync_to_it.py
echo "DONE sync 15min $(date)"
