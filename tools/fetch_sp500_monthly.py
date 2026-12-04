"""Month-end closes of the S&P 500 price index (^GSPC) from Yahoo's daily history, for m07/vol.py.

    python tools/fetch_sp500_monthly.py      # writes inputs/m07/sp500_monthly_close.csv

Yahoo's monthly bars for ^GSPC start in 1985, so the daily closes (from 30 Dec 1927) are fetched and the
last close of each month is kept. RESEARCH (Yahoo Finance; before March 1957 the series is the S&P 90
composite spliced by the data provider). Price index only: no dividends. Needs query1.finance.yahoo.com.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from refined_screen import get  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "inputs" / "m07" / "sp500_monthly_close.csv"


def main():
    now = int(datetime.now(timezone.utc).timestamp())
    d = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?period1=-1330000000&period2={now}&interval=1d"))["chart"]["result"][0]
    close, off = d["indicators"]["quote"][0]["close"], d["meta"].get("gmtoffset", 0)
    last = {}
    for t, c in zip(d["timestamp"], close):
        if c is not None:
            day = datetime.fromtimestamp(t + off, tz=timezone.utc).date()
            last[day.strftime("%Y-%m")] = (day.isoformat(), c)
    this_month = datetime.now(timezone.utc).strftime("%Y-%m")
    rows = [(m, *v) for m, v in sorted(last.items()) if m < this_month]      # complete months only
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("month,last_trading_day,close\n" + "\n".join(f"{m},{d_},{c:.4f}" for m, d_, c in rows) + "\n")
    print(f"wrote {OUT}: {len(rows)} months, {rows[0][0]} to {rows[-1][0]}")


if __name__ == "__main__":
    main()
