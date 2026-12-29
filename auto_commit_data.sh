#!/bin/bash
cd "$(dirname "$0")" || exit 1
LOCK=/tmp/auto_commit_data.lock
mkdir "$LOCK" 2>/dev/null || exit 0
trap 'rmdir "$LOCK"' EXIT
FILES="laporan.json laporan-jira.json laporan-weekly.json laporan-monthly.json ai_agent_activities.json"
git diff --quiet -- $FILES && exit 0
git add -- $FILES
git commit -m "data: update laporan $(date '+%Y-%m-%d %H:%M')" -- $FILES || exit 1
git push origin main
