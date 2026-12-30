"""Shared pieces that every script uses to talk to Sleeper.

Sleeper's API is free, read-only and needs no password.
"""

import json
import sys
import urllib.request

# A new season gets a new league ID, so update this each year.
LEAGUE_ID = "1389360805828386816"  # 2026 season
SLEEPER = "https://api.sleeper.app/v1"


def fetch(path, allow_empty=False):
    """Ask Sleeper for one page of data. An empty answer usually means a wrong ID."""
    with urllib.request.urlopen(f"{SLEEPER}/{path}", timeout=60) as response:
        data = json.load(response)
    if not data and not allow_empty:
        raise SystemExit(f"Sleeper returned nothing for {path}. Check LEAGUE_ID.")
    return data


def current_season():
    return fetch(f"league/{LEAGUE_ID}")["season"]


def chosen_season():
    """The season typed after the script's name, such as 2025, or the league's."""
    return sys.argv[1] if len(sys.argv) > 1 else current_season()


def team_and_manager(roster, managers):
    """Return a roster's team name and its manager's username."""
    manager = managers.get(roster["owner_id"], {})
    username = manager.get("display_name", "(no manager)")
    team = (manager.get("metadata") or {}).get("team_name") or username
    return " ".join(team.split()), username  # also removes stray spaces
