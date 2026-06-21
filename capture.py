"""CLV-Tracker — capture. Standalone, no dependencies beyond the stdlib.

Captures over/under PLAYER-PROP lines from The Odds API, timestamped and tagged
(open|close), append-only to a CSV — so you can measure line movement and
closing-line value (CLV) for ANY sport/market: MLB pitcher strikeouts, NHL shots
on goal, NBA points, etc. Just point SPORT/MARKET at what you want.

Config (env or a .env file next to this script):
  ODDS_API_KEY   your the-odds-api.com key (required)
  SPORT          default: baseball_mlb        (e.g. icehockey_nhl)
  MARKET         default: pitcher_strikeouts  (e.g. player_shots_on_goal)
  REGIONS        default: us                  (us,us2,eu widens books, costs more)

Run it twice a day — once early (open), once near game time (close):
  python capture.py open
  python capture.py close [--csv data/line_history.csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API = "https://api.the-odds-api.com/v4"
FIELDS = ["date", "captured_at", "tag", "event", "player",
          "line", "over_odds", "under_odds", "book"]


def _load_dotenv() -> None:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def _get(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "CLV-Tracker"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def capture(tag: str, csv_path: str) -> None:
    _load_dotenv()
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        sys.exit("ERROR: set ODDS_API_KEY (copy .env.example -> .env)")
    sport = os.environ.get("SPORT", "baseball_mlb")
    market = os.environ.get("MARKET", "pitcher_strikeouts")
    regions = os.environ.get("REGIONS", "us")

    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    ts = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    events = _get(f"{API}/sports/{sport}/events?apiKey={key}")
    rows = []
    for e in events:
        eid = e["id"]
        label = f"{e.get('away_team','')} @ {e.get('home_team','')}"
        try:
            d = _get(f"{API}/sports/{sport}/events/{eid}/odds?apiKey={key}"
                     f"&regions={regions}&markets={market}&oddsFormat=american")
        except Exception:  # one bad event shouldn't sink the capture
            continue
        seen: dict = {}  # player -> (line, over, under, book) — first complete pair
        for bm in d.get("bookmakers", []):
            book = bm.get("key", "")
            for m in bm.get("markets", []):
                if m.get("key") != market:
                    continue
                over, under = {}, {}
                for o in m.get("outcomes", []):
                    pl, side = o.get("description"), (o.get("name") or "").lower()
                    pt, pr = o.get("point"), o.get("price")
                    if pl is None or pt is None or pr is None:
                        continue
                    (over if side == "over" else under)[pl] = (pt, pr)
                for pl, (pt, pr) in over.items():
                    if pl not in seen and pl in under and under[pl][0] == pt:
                        seen[pl] = (pt, pr, under[pl][1], book)
        for pl, (line, oo, uo, book) in seen.items():
            rows.append({"date": date_str, "captured_at": ts, "tag": tag,
                         "event": label, "player": pl, "line": line,
                         "over_odds": oo, "under_odds": uo, "book": book})

    if os.path.dirname(csv_path):
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    is_new = not os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            w.writeheader()
        w.writerows(rows)
    print(f"[{ts}] capture {tag}: {len(rows)} props ({sport}/{market}) -> {csv_path}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Capture open/close prop lines for CLV.")
    ap.add_argument("tag", nargs="?", default="close", choices=["open", "close"])
    ap.add_argument("--csv", default="data/line_history.csv")
    a = ap.parse_args(argv)
    capture(a.tag, a.csv)


if __name__ == "__main__":
    main()
