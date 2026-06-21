# CLV-Tracker

A tiny, standalone tool to measure **closing-line value (CLV)** and **line
movement** on over/under player props — for any sport/market on
[The Odds API](https://the-odds-api.com/).

CLV is the only non-overfittable proof of a betting edge: if your picks
consistently get a **better number than where the line closes**, you're beating
the market, regardless of short-run wins and losses. This tool builds the record
to prove (or disprove) that — instead of trusting a backtest.

No dependencies beyond the Python standard library.

## What it does
1. **`capture.py`** — snapshots every player's prop line, timestamped and tagged
   `open` or `close`, append-only to `data/line_history.csv`. Run it twice a day.
2. **`clv.py`** — pairs each player's open vs close, de-vigs both into a fair
   probability, and reports how much lines move + the biggest movers (sharp-money
   candidates). Exposes `clv_of_pick()` to score a real pick's CLV.

## Setup
```bash
cp .env.example .env        # then put your Odds API key in it
python clv.py               # works once you have capture data
```
`.env`:
```
ODDS_API_KEY=...            # from the-odds-api.com
SPORT=baseball_mlb          # icehockey_nhl, basketball_nba, ...
MARKET=pitcher_strikeouts   # player_shots_on_goal, player_points, ...
REGIONS=us                  # us,us2,eu = more books (incl. Pinnacle), more cost
```

## Use (run twice daily)
```bash
python capture.py open      # early, when lines first post
python capture.py close     # near game time = the "close"
python clv.py               # analyze movement + CLV
```
Cron (`run.sh` wraps it):
```
0 13 * * *  /path/CLV-Tracker/run.sh open  >> /path/CLV-Tracker/capture.log 2>&1
15 22 * * * /path/CLV-Tracker/run.sh close >> /path/CLV-Tracker/capture.log 2>&1
```

## Works for any over/under prop market
Point `SPORT`/`MARKET` at what you want — e.g. **NHL shots on goal**
(`icehockey_nhl` / `player_shots_on_goal`), **NBA points**, **MLB strikeouts**.
The capture and CLV math are market-agnostic.

## How to read it
- **Do lines move much?** Small fair-prob moves ⇒ little CLV to capture (efficient).
  Bigger moves ⇒ room exists.
- **Biggest movers** = where sharp money likely came in. Over time, do bets aligned
  with the move beat the close?
- **`clv_of_pick(side, your_american, close_over, close_under)`** ⇒ positive means
  you beat the close. Track it across many picks; sustained positive CLV = real edge.

## Notes
- Costs ~1 Odds API credit per event per region per capture. Keep `REGIONS=us` to
  stay cheap; widen only when you want more books.
- `data/` and `.env` are gitignored.
