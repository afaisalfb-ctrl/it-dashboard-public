#!/bin/bash
cd "$(dirname "$0")"
/usr/bin/python3 ./team_agent_live.py >> /tmp/team_agent_live.log 2>&1
tail -n 6 /tmp/team_agent_live.log
