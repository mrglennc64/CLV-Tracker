"""CLV-Tracker — analyze. Standalone (stdlib only).

Reads the line_history.csv built by capture.py, pairs each player's earliest
(open) vs latest (close) capture per date, de-vigs both into a fair P(over), and
reports how much lines MOVE open->close (the size of the inefficiency) and the
biggest movers (sharp-money candidates). Also exposes clv_of_pick() — the reusable
closing-line-value calc.

CLV is the only non-overfittable proof of edge: if your picks consistently get a
better number than the close, you're beating the market, regardless of short-run
wins/losses.

    python clv.py [data/line_history.csv]
"""
from __future__ import annotations

import csv
import statistics
import sys
from collections import defaultdict

DEFAULT = "data/line_history.csv"


def american_to_decimal(a: float) -> float:
    a = float(a)
    return 1 + a / 100.0 if a > 0 else 1 + 100.0 / abs(a)


def fair_over(over_am, under_am):
    """De-vigged P(over) from a two-sided American price; None if unusable."""
    try:
        io = 1.0 / american_to_decimal(over_am)
        iu = 1.0 / american_to_decimal(under_am)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    return io / (io + iu) if (io + iu) else None


def clv_of_pick(side: str, your_american, close_over_am, close_under_am):
    """No-vig CLV of a pick: de-vigged CLOSE prob of your side minus your price's
    break-even prob. Positive => you beat the close."""
    cf = fair_over(close_over_am, close_under_am)
    if cf is None:
        return None
    close_fair = cf if side == "over" else 1 - cf
    return close_fair - 1.0 / american_to_decimal(your_american)


def main(argv) -> int:
    path = argv[0] if argv else DEFAULT
    try:
        rows = list(csv.DictReader(open(path, encoding="utf-8")))
    except FileNotFoundError:
        print(f"no capture file yet at {path} — run capture.py (open + close) first")
        return 0

    g = defaultdict(list)
    for r in rows:
        g[(r["date"], r["player"])].append(r)

    moves = []
    for (date, player), caps in g.items():
        caps.sort(key=lambda r: r["captured_at"])
        o, c = caps[0], caps[-1]
        if o["captured_at"] == c["captured_at"]:
            continue
        fo = fair_over(o["over_odds"], o["under_odds"])
        fc = fair_over(c["over_odds"], c["under_odds"])
        if fo is None or fc is None:
            continue
        moves.append((date, player, float(o["line"]), float(c["line"]), fo, fc))

    print(f"capture file: {path}   rows {len(rows)}   players paired {len(moves)}")
    if not moves:
        print("Need at least one OPEN and one CLOSE capture per player before there's "
              "movement to analyze. Keep the two daily captures running.")
        return 0

    fair_moves = [abs(m[5] - m[4]) for m in moves]
    line_changed = sum(1 for m in moves if m[2] != m[3])
    print("\n=== LINE MOVEMENT (open -> close) ===")
    print(f"  half-point line changed: {line_changed}/{len(moves)}")
    print(f"  fair P(over) move: mean {statistics.mean(fair_moves):.3f}  "
          f"median {statistics.median(fair_moves):.3f}  max {max(fair_moves):.3f}")
    print(f"  avg available CLV if you front-ran every move: "
          f"~{statistics.mean(fair_moves)*100:.1f}% (upper bound; direction unknown in advance)")

    print("\n=== BIGGEST MOVERS (sharp-money candidates) ===")
    for date, pl, lo, lc, fo, fc in sorted(moves, key=lambda m: -abs(m[5] - m[4]))[:10]:
        toward = "OVER" if fc > fo else "UNDER"
        line = f"{lo}->{lc}" if lo != lc else f"{lo}"
        print(f"  {date} {pl:22} line {line:9} fairP(over) {fo:.2f}->{fc:.2f} "
              f"({(fc-fo)*100:+.0f}pts toward {toward})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
