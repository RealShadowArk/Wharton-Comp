"""Final Report fact pack (2 Dec 2026): every figure, table and number for Sections 2 and 3.

    python tools/final_report_pack.py     # -> outputs/final_report/ (fig*.png, fact_pack.md)

Facts only, no report prose: under the competition's AI rule the team writes the text, grades and reasons.
Everything is rebuilt from files already in the repo:
- outputs/portfolio/final_report_holdings_table.md (python tools/portfolio_value.py --report-table) and
  inputs/portfolio/holdings_2026-11-06.csv: the frozen WInS portfolio at the original $300,000;
- outputs/screen/ (17 Nov): alpha/beta of each holding against its iShares global sector ETF, country grades;
- inputs/m04/yahoo_monthly (m04.frontier.returns): 60-month risk shares; outputs/m04/frontier_points_2021-10_all.csv;
- outputs/m07/ (M07 TEST, both histories): wealth fan, 2033 leftover, 2031 ranges, crash replays;
- outputs/M03_Valuation_WKL.AS.md and outputs/round2/Round2_scorecard_wave3_g3.md: the one-stock walkthrough.
Look-through weights are RESEARCH from fund documents (sources in LOOK_SRC); the GICS sector and region of each
stock are RESEARCH (company classification) and the region grouping follows FTSE (VXUS's index): Taiwan and China
are emerging markets.
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "outputs" / "final_report"
ACCOUNT = 300_000

# validated categorical slots (dataviz reference palette, light surface): 1 blue, 2 orange, 3 aqua; blue ramp for bands
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
BLUE_100, BLUE_250, BLUE_600 = "#cce3fd", "#84b9f3", "#1757ac"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
WITH, WITHOUT = BLUE, ORANGE  # an entity keeps its colour in every chart
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"], "font.size": 9,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight",
    "text.parse_math": False})  # dollar signs in labels are text, not maths
WIDTH = 6.5  # inches: the text width inside 1-inch margins

SLEEVE = {"ETF (core)": "Core ETFs", "ETF (sector tilt)": "Sector tilts", "Stock": "Individual stocks",
          "Stock (ADR)": "Individual stocks", "ETF (Treasury ladder)": "Treasury ladder", "Treasury Bond": "Treasury ladder",
          "Cash": "Cash"}
SLEEVE_ORDER = ["Treasury ladder", "Core ETFs", "Sector tilts", "Individual stocks", "Cash"]
# ticker -> (country, GICS sector, id in the 17 Nov screen, region (FTSE grouping), AI group from the holdings file)
STOCK = {"NVDA": ("USA", "Information Technology", "NVDA", "United States"),
         "2454": ("TWN", "Information Technology", "2454.TW", "Emerging markets"),
         "ADBE": ("USA", "Information Technology", "ADBE", "United States"),
         "WTKWY": ("NLD", "Industrials", "WKL.AS", "Europe"),
         "OTEX": ("CAN", "Information Technology", "OTEX", "Canada"),
         "TCOM": ("CHN", "Consumer Discretionary", "9961.HK", "Emerging markets"),
         "EEFT": ("USA", "Financials", "EEFT", "United States"),
         "DECK": ("USA", "Consumer Discretionary", "DECK", "United States"),
         "ADDYY": ("DEU", "Consumer Discretionary", "ADS.DE", "Europe"),
         "SNY": ("FRA", "Health Care", "SAN.PA", "Europe")}
TILT = {"XLI": "Industrials", "XLK": "Information Technology", "XLV": "Health Care", "XLF": "Financials"}
VOO_W = {"Information Technology": .3787, "Financials": .1229, "Communication Services": .0950, "Health Care": .0928,
         "Consumer Discretionary": .0914, "Industrials": .0831, "Consumer Staples": .0450, "Energy": .0348,
         "Utilities": .0198, "Materials": .0183, "Real Estate": .0180}
VXUS_REGION = {"Europe": .360, "Pacific": .291, "Emerging markets": .264, "Canada": .077, "Middle East": .008}
NVDA_W = {"VOO": .061, "XLK": .1545}
TAIWAN_VXUS = .093
LOOK_SRC = ("VOO sectors: Vanguard, 31 Aug 2026 (tools/etf_review.py [V1]); VXUS regions: 30 Jun 2026 (nai500.com blog, secondary; "
            "Vanguard's 30 Sep 2026 fact sheet gives countries: Japan 16.1%, Taiwan 9.3%, UK 8.1%, Canada 7.9%, China 6.9%, Korea 6.7%); "
            "Nvidia 6.1% of the S&P 500 (Trefis, 13 Nov 2026) and 15.45% of XLK (StockAnalysis, 19 Oct 2026)")
LADDER_YEAR = {"IBTM": 2033, "IBTO": 2034, "IBTP": 2035, "IBTQ": 2036, "IBTR": 2037, "B-T-4.750-15022037": 2038,
               "B-T-4.500-15052038": 2039, "B-T-4.375-15112039": 2040, "B-T-4.250-15112040": 2041, "B-T-3.125-15112041": 2042}
# M12 rank and 2% loss-budget maximum of each holding (outputs/round2/Round2_scorecard_*.md: akshajk, wave3_g1, akshajp, wave3_g3,
# wave3_g2, Akshat's set, consumer_pharma)
TESTS = [("NVDA", "1 of 16", "yes", 7247), ("2454", "11 of 16", "no", 12529), ("ADBE", "2 of 6", "yes", 11636),
         ("WTKWY", "12 of 19", "no", 14924), ("OTEX", "9 of 14", "no", 16719), ("TCOM", "1 of 8", "yes", 10258),
         ("EEFT", "not scored", "-", 9185), ("DECK", "1 of 13", "yes", 8471), ("ADDYY", "6 of 13", "no", 11668), ("SNY", "3 of 5", "no", 21517)]
COUNTRY = {"USA": "United States", "TWN": "Taiwan", "NLD": "Netherlands", "CAN": "Canada", "CHN": "China",
           "DEU": "Germany", "FRA": "France"}
PAY, RATE = 50_000, 0.0524


def money(x):
    return f"${x:,.0f}"


def pct(x, d=1):
    return f"{x:.{d}%}"


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def holdings():
    rows = []
    for line in (ROOT / "outputs/portfolio/final_report_holdings_table.md").read_text().splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 5 and c[3].startswith("$"):
            rows.append(dict(ticker=c[0], name=c[1], type=c[2], amount=float(c[3].strip("$").replace(",", "")),
                             sleeve=SLEEVE[c[2]]))
    assert abs(sum(r["amount"] for r in rows) - ACCOUNT) < 0.05, "holdings table does not total $300,000"
    return rows


def groups_from_file():
    return {r["id"]: r["group"] for r in csv.DictReader(open(ROOT / "inputs/portfolio/holdings_2026-11-06.csv"))}


# ---------- Section 2 numbers ----------
def section2(H):
    amt = {h["ticker"]: h["amount"] for h in H}
    sleeves = {s: sum(h["amount"] for h in H if h["sleeve"] == s) for s in SLEEVE_ORDER}
    counts = {s: sum(1 for h in H if h["sleeve"] == s) for s in SLEEVE_ORDER}
    inv = [h for h in H if h["sleeve"] != "Cash"]
    w = np.array([h["amount"] for h in inv]) / ACCOUNT
    hhi = float((w ** 2).sum())
    top = sorted(inv, key=lambda h: -h["amount"])
    # regions (whole account)
    region = {"United States": amt["VOO"] + sum(amt[t] for t in TILT) + sleeves["Treasury ladder"] + sleeves["Cash"]}
    for r, x in VXUS_REGION.items():
        region[r] = region.get(r, 0) + amt["VXUS"] * x
    for t, (_, _, _, reg) in STOCK.items():
        region[reg] = region.get(reg, 0) + amt[t]
    # equity sectors (equity only: core, tilts, stocks)
    sector = {k: amt["VOO"] * v for k, v in VOO_W.items()}
    for t, s in TILT.items():
        sector[s] += amt[t]
    for t, (_, s, _, _) in STOCK.items():
        sector[s] += amt[t]
    sector["International via VXUS (sector split not collected)"] = amt["VXUS"]
    equity = sleeves["Core ETFs"] + sleeves["Sector tilts"] + sleeves["Individual stocks"]
    nvda = {"Direct": amt["NVDA"], "Through VOO": amt["VOO"] * NVDA_W["VOO"], "Through XLK": amt["XLK"] * NVDA_W["XLK"]}
    taiwan = {"MediaTek (direct)": amt["2454"], "Through VXUS": amt["VXUS"] * TAIWAN_VXUS}
    grp = groups_from_file()
    ai = {}
    for t in STOCK:
        ai[grp[t if t != "2454" else "2454"]] = ai.get(grp[t], 0) + amt[t]
    return dict(amt=amt, sleeves=sleeves, counts=counts, hhi=hhi, n_eff=1 / hhi, top=top, region=region, sector=sector,
                equity=equity, nvda=nvda, taiwan=taiwan, ai=ai)


def risk_shares(S):
    from m04 import frontier as fr
    R = fr.returns("2021-10")  # 60 monthly USD returns, Nov 2021-Oct 2026, columns fr.ASSETS
    a = S["amt"]
    w = np.array([a["VOO"], a["VXUS"], a["XLI"], a["XLK"], a["XLV"], a["XLF"], S["sleeves"]["Individual stocks"],
                  S["sleeves"]["Treasury ladder"], S["sleeves"]["Cash"]]) / ACCOUNT
    cov = np.cov(R, rowvar=False) * 12
    var = float(w @ cov @ w)
    share = w * (cov @ w) / var
    idx = {"Core ETFs": [0, 1], "Sector tilts": [2, 3, 4, 5], "Individual stocks": [6], "Treasury ladder": [7], "Cash": [8]}
    return {s: (float(w[i].sum()), float(share[i].sum())) for s, i in idx.items()}, var ** 0.5


def screen_rows():
    sc = {r["ticker"]: r for r in csv.DictReader(open(ROOT / "outputs/screen/refined_screen_2026-11-17.csv"))}
    cg = {r["iso3"]: r for r in csv.DictReader(open(ROOT / "outputs/screen/country_grades_2026-11-17.csv"))}
    return sc, cg


# ---------- Section 3 numbers (M07) ----------
def m07_paths(start):
    return list(csv.DictReader(open(ROOT / f"outputs/m07/M07_path_summary_{start}.csv")))


_EXACT = {}


def exact(start):
    """Every path of M07's block bootstrap for one history (m07.exact): no sampling error."""
    if start not in _EXACT:
        import m07.exact as mx
        _EXACT[start] = mx.from_2027(start)
    return _EXACT[start]


def m07_fan(start):
    return exact(start)["fan"]


def exact_stats(start, share):
    import m07.exact as mx
    d = exact(start)
    g = sorted(share * x for x in d["left"])
    return dict(n=d["n"], funded=d["funded"], zero=d["zero"], q=mx.quantiles(d["left"], share), worst5=sum(g[: len(g) // 20]) / (len(g) // 20))


def summary_block(header):
    """Rows of the markdown tables that follow each occurrence of a heading in M07_summary.md."""
    parts = (ROOT / "outputs/m07/M07_summary.md").read_text().split(header)[1:]
    out = []
    for p in parts:
        rows, started = [], False
        for line in p.splitlines():
            if line.startswith("|"):
                started = True
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                if not set(line) <= set("|-: "):
                    rows.append(c)
            elif started:
                break
        out.append(rows[1:])  # drop the header row
    return out


def gift_stats(P, share):
    g = np.array([float(p["facility_gift"]) for p in P if p["policy_id"] == share and p["state_id"] == "FROM_2027"])
    ok = np.array([p["all_payments_success"] == "True" for p in P if p["policy_id"] == share and p["state_id"] == "FROM_2027"])
    q = {k: float(np.percentile(g, k)) for k in (5, 10, 25, 50, 75, 90, 95)}
    worst = np.sort(g)[: max(1, len(g) // 20)].mean()
    return dict(n=len(g), funded=ok.mean(), zero=(g == 0).mean(), q=q, worst5=worst)


def cond_2031():
    """The 2033 leftover seen from a known 2031 balance, 1940-2025 history (Pat 4 Dec: the Depression is not counted):
    every one of the 86 equally likely two-year outcomes (m07.exact), from the 10th, 50th and 90th percentile balances."""
    import m07.exact as mx
    import m07.sim as ms
    out = []
    for name, p in (("Weak markets to 2031 (10th percentile balance)", 0.10), ("Typical (median balance)", 0.50),
                    ("Strong markets to 2031 (90th percentile balance)", 0.90)):
        bal = ms.q(exact(1940)["w31"], p)
        c = mx.from_2031(1940, bal)
        q = mx.quantiles(c["left"])
        out.append(dict(name=name, balance=bal, funded=c["funded"], q={k: q[k] for k in (5, 10, 50, 90)}))
    return out


def reserve_at(y):
    """Cost at the start of 2033 of ten $50,000 payments (start of 2033-2042) if bonds then yield y."""
    return sum(PAY / (1 + y) ** k for k in range(10))


def reserve_runoff(R):
    rows, b = [], R
    for y in range(2033, 2043):
        after = b - PAY
        rows.append((y, b, after))
        b = after * (1 + RATE)
    return rows


# ---------- figures ----------
def fig_allocation(S, path):
    fig, ax = plt.subplots(figsize=(WIDTH, 2.3))
    names = SLEEVE_ORDER[::-1]
    vals = [S["sleeves"][s] for s in names]
    ax.barh(names, vals, color=BLUE, height=0.55)
    for i, v in enumerate(vals):
        ax.text(v + 2500, i, f"{money(v)} ({v / ACCOUNT:.1%})", va="center", fontsize=8.5)
    ax.set_xlim(0, max(vals) * 1.28)
    ax.set_xlabel("Amount at the original $300,000 (US dollars)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    ax.grid(axis="y", visible=False)
    fig.savefig(path)
    plt.close(fig)


def fig_holdback(rows, path):
    """2033 leftover given to the facility at each hold-back (1940-2025 history), with the 90% and 95% minimums."""
    fig, ax = plt.subplots(figsize=(WIDTH, 2.3))
    for i, (lab, g) in enumerate(rows):
        y = len(rows) - 1 - i
        range_row(ax, y, g["q"], WITHOUT, None)
        ax.plot([g["q"][5]], [y], "|", ms=12, mew=2, color=INK)
        ax.text(g["q"][90] + 8000, y, f"at least {money(g['q'][10])} (90%) or {money(g['q'][5])} (95%); median {money(g['q'][50])}",
                va="center", fontsize=8)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlim(0, 760_000)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    ax.set_xlabel("Contribution to the facility in 2033 (thin line: 10th to 90th percentile; thick: 25th to 75th; dot: median; black tick: 5th)")
    ax.grid(axis="y", visible=False)
    fig.savefig(path)
    plt.close(fig)


def fig_2031_min(cond, path):
    """The 2033 contribution as seen from a known 2031 balance (1940-2025 history, no hold-back)."""
    fig, ax = plt.subplots(figsize=(WIDTH, 2.4))
    names = ["Weak markets to 2031", "Typical", "Strong markets to 2031"]
    for i, c in enumerate(cond):
        y = len(cond) - 1 - i
        ax.plot([c["q"][5], c["q"][90]], [y, y], color=WITHOUT, lw=2, solid_capstyle="round")
        ax.plot([c["q"][50]], [y], "o", ms=8, color=WITHOUT, mec="white", mew=2)
        ax.plot([c["q"][5]], [y], "|", ms=12, mew=2, color=INK)
        ax.text(c["q"][5], y + 0.2, f"at least {money(c['q'][5])} (95%); median {money(c['q'][50])}; upper end {money(c['q'][90])}",
                va="bottom", fontsize=8)
    ax.set_yticks(range(len(cond)))
    ax.set_yticklabels([f"{n}\n(balance {money(c['balance'])})" for n, c in zip(names, cond)][::-1], fontsize=8)
    ax.set_ylim(-0.5, len(cond) - 0.3)
    ax.set_xlim(0, 700_000)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    ax.set_xlabel("2033 contribution seen from the start of 2031 (line: 95% minimum to the 90th percentile; dot: median)")
    ax.grid(axis="y", visible=False)
    fig.savefig(path)
    plt.close(fig)


def fig_wealth(fans, path):
    fig, axes = plt.subplots(1, len(fans), figsize=(WIDTH, 2.9), sharey=True, squeeze=False)
    axes = axes[0]
    for ax, (title, rows) in zip(axes, fans):
        yr = [r["year"] for r in rows]
        ax.fill_between(yr, [r["p10"] for r in rows], [r["p90"] for r in rows], color=BLUE_100, lw=0, label="Middle 80% of paths")
        ax.fill_between(yr, [r["p25"] for r in rows], [r["p75"] for r in rows], color=BLUE_250, lw=0, label="Middle 50%")
        ax.plot(yr, [r["p50"] for r in rows], color=BLUE_600, lw=2, label="Median")
        ax.plot(yr, [r["floor"] for r in rows], color=ORANGE, lw=2, ls=(0, (4, 2)), label="Floor (reserve needed in 2033)")
        ax.set_title(title, fontsize=9)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
        ax.set_xticks(yr)
        ax.tick_params(axis="x", labelsize=8)
    axes[0].set_ylabel("Wealth at the start of the year")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def range_row(ax, y, q, color, label):
    ax.plot([q[10], q[90]], [y, y], color=color, lw=2, solid_capstyle="round")
    ax.plot([q[25], q[75]], [y, y], color=color, lw=7, solid_capstyle="butt", alpha=0.55)
    ax.plot([q[50]], [y], "o", ms=8, color=color, mec="white", mew=2, label=label)


def fig_leftover(stats, path):
    fig, ax = plt.subplots(figsize=(WIDTH, 2.1))
    labels = []
    for i, (lab, color, st) in enumerate(stats):
        y = len(stats) - 1 - i
        range_row(ax, y, st["q"], color, lab)
        ax.text(st["q"][90] + 8000, y, f"median {money(st['q'][50])}; all payments funded in {st['funded']:.1%} of paths",
                va="center", fontsize=8)
        labels.append(lab)
    ax.set_yticks(range(len(stats)))
    ax.set_yticklabels(labels[::-1])
    ax.set_ylim(-0.7, len(stats) - 0.3)
    ax.set_xlim(0, 820_000)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    ax.set_xlabel("Leftover in 2033 after forming the reserve (thin line: 10th to 90th percentile; thick: 25th to 75th; dot: median)")
    ax.grid(axis="y", visible=False)
    fig.savefig(path)
    plt.close(fig)


def fig_2031(known, path):
    fig, ax = plt.subplots(figsize=(WIDTH, 2.8))
    states = ["Weak markets to 2031\n(10th percentile balance)", "Typical\n(median balance)", "Strong markets to 2031\n(90th percentile balance)"]
    for k, (lab, color) in enumerate((("With the Great Depression (1928-2025)", WITH), ("Without (1940-2025)", WITHOUT))):
        for i, row in enumerate(known[k]):
            p10, p50, p90 = (float(x.strip("$").replace(",", "")) for x in row[3:6])
            y = (2 - i) + (0.17 if k == 0 else -0.17)
            ax.plot([p10, p90], [y, y], color=color, lw=2, solid_capstyle="round")
            ax.plot([p50], [y], "o", ms=7, color=color, mec="white", mew=1.5, label=lab if i == 0 else None)
            ax.text(p90 + 8000, y, f"{money(p10)} to {money(p90)}", va="center", fontsize=7.5)
    ax.set_yticks([2, 1, 0])
    ax.set_yticklabels(states, fontsize=8)
    ax.set_xlim(0, 960_000)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    ax.set_xlabel("2033 facility contribution capacity seen from the start of 2031 (line: 10th to 90th percentile; dot: median)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper right", fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def fig_reserve(rows, path):
    fig, ax = plt.subplots(figsize=(WIDTH, 2.4))
    yrs = [r[0] for r in rows]
    ax.bar(yrs, [r[1] for r in rows], color=BLUE, width=0.6)
    for y, b, _ in rows[::3] + [rows[-1]]:
        ax.text(y, b + 6000, money(b), ha="center", fontsize=7.5)
    ax.set_xticks(yrs)
    ax.set_ylabel("Reserve before each payment")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    ax.set_ylim(0, rows[0][1] * 1.15)
    ax.grid(axis="x", visible=False)
    fig.savefig(path)
    plt.close(fig)


def fig_risk(rs, path):
    fig, ax = plt.subplots(figsize=(WIDTH, 2.5))
    names = [s for s in SLEEVE_ORDER if s != "Cash"][::-1]
    y = np.arange(len(names))
    m = [rs[s][0] for s in names]
    r = [rs[s][1] for s in names]
    ax.barh(y + 0.18, m, height=0.32, color=BLUE, label="Share of money")
    ax.barh(y - 0.18, r, height=0.32, color=ORANGE, label="Share of risk (variance)")
    for i in range(len(names)):
        ax.text(m[i] + 0.01, y[i] + 0.18, pct(m[i]), va="center", fontsize=7.5)
        ax.text(max(r[i], 0) + 0.01, y[i] - 0.18, pct(r[i]), va="center", fontsize=7.5)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_xlim(min(0, min(r) - 0.02), max(max(m), max(r)) * 1.18)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper right", fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def fig_frontier(path):
    rows = list(csv.DictReader(open(ROOT / "outputs/m04/frontier_points_2021-10_all.csv")))
    fig, ax = plt.subplots(figsize=(WIDTH, 2.9))
    for curve, color, lab in (("classic", BLUE, "Classic frontier (best past mix)"), ("resampled", ORANGE, "Resampled frontier (Michaud)")):
        pts = sorted((float(r["volatility"]), float(r["return"])) for r in rows if r["curve"] == curve)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=2, label=lab)
    mix = [r for r in rows if r["curve"] == "our mix"][0]
    ax.plot(float(mix["volatility"]), float(mix["return"]), "o", ms=9, color=AQUA, mec=INK, mew=1, label="Our IPS mix")
    ax.annotate(f"Our IPS mix ({float(mix['return']):.1%} return, {float(mix['volatility']):.1%} volatility)",
                (float(mix["volatility"]), float(mix["return"])), xytext=(10, -4), textcoords="offset points", fontsize=8)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.05))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Volatility a year (Nov 2021 to Oct 2026, monthly)")
    ax.set_ylabel("Average return a year")
    ax.legend(loc="upper left", fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def fig_replays(rows, path):
    fig, ax = plt.subplots(figsize=(WIDTH, 2.6))
    names = [r[0].replace(" (stand-in for an AI-bubble burst)", "") for r in rows][::-1]
    vals = [float(r[3].strip("$").replace(",", "")) for r in rows][::-1]
    ax.barh(names, vals, color=BLUE, height=0.55)
    for i, (r, v) in enumerate(zip(rows[::-1], vals)):
        ax.text(v + 3000, i, money(v) + ("" if r[2] == "yes" else f"  ({r[2].replace('NO: ', 'payments ')})"), va="center", fontsize=7.5)
    ax.set_xlim(0, max(vals) * 1.35)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    ax.set_xlabel("Leftover in 2033 after forming the reserve (which covers all ten payments)")
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="y", visible=False)
    fig.savefig(path)
    plt.close(fig)


# ---------- the fact pack ----------
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    H = holdings()
    S = section2(H)
    rs, vol = risk_shares(S)
    sc, cg = screen_rows()
    st = {(s, sh): exact_stats(s, float(sh.split("_")[1])) for s in (1928, 1940) for sh in ("share_1.00", "share_0.90", "share_0.80")}
    replays = summary_block("## Crash replays")[0]
    import m07.sim as ms
    reserve = ms.form_reserve(0, ms.BOND_YIELD)["reserve_required"]
    run = reserve_runoff(reserve)

    figs = [("fig1_allocation.png", "The WInS portfolio at the original $300,000, by sleeve", "2"),
            ("fig2_wealth_floor.png", "Projected wealth and the floor, 2027-2033 (Laura's $300,000 + $150,000 plan, M07 BASE, all 7,396 paths, 1940-2025 history)", "3"),
            ("fig3_leftover_2033.png", "The 2033 facility contribution at each hold-back, with its minimums", "3"),
            ("fig4_range_2031.png", "The minimum 2033 contribution as it would look from the start of 2031", "3"),
            ("fig5_reserve.png", "The operating reserve paying ten $50,000 payments, 2033-2042 (at the locked 5.24% ladder yield)", "3"),
            ("fig6_risk_vs_money.png", "Where the money is and where the risk comes from (60 months to Oct 2026)", "2"),
            ("fig7_frontier.png", "Our IPS mix against a historical efficient frontier (diagnostic only)", "2"),
            ("fig8_replays.png", "Crash replays: historical crashes placed just before 2033", "3")]
    fig_allocation(S, OUT / figs[0][0])
    # Pat 4 Dec: the headline history excludes the Great Depression (1940-2025); the 1928-2025 run stays as a sensitivity
    fig_wealth([("S&P 500 history 1940-2025 (Great Depression excluded)", m07_fan(1940))], OUT / figs[1][0])
    fig_holdback([(f"Hold-back {hb}", st[(1940, sh)]) for sh, hb in (("share_1.00", "0%"), ("share_0.90", "10%"), ("share_0.80", "20%"))],
                 OUT / figs[2][0])
    cond = cond_2031()
    fig_2031_min(cond, OUT / figs[3][0])
    fig_reserve(run, OUT / figs[4][0])
    fig_risk(rs, OUT / figs[5][0])
    fig_frontier(OUT / figs[6][0])
    fig_replays(replays, OUT / figs[7][0])

    a = S["amt"]
    L = ["# Final Report fact pack (2 Dec 2026)", "",
         "Generated by `python tools/final_report_pack.py`. **Facts, tables and charts only. The report text, the co-sponsor language, "
         "the reflection and every judgment are the team's own** (competition AI rule; cite AI use in APA). Labels: CASE (case study), "
         "RESEARCH (sourced data), ASSUMPTION (our input), TEST (model output, not a forecast). "
         "**Simulation and backtest results do not prove future outcomes.**", "",
         "## Figures (300 dpi PNG, 6.5 inches wide; APA: number in bold and title in italics above each figure, a 'Note.' below)", ""]
    L += table(["File", "Suggested title (edit freely)", "Section"], [(f"`{f}`", t, s) for f, t, s in figs])
    L += ["", "Sources for the figure notes: Figures 1 and 6 from the WInS holdings (6 Nov 2026) and Yahoo Finance monthly prices; "
          "Figures 2-5 and 8 from our M07 block bootstrap (every path, TEST); Figure 7 from our M04 frontier diagnostic (TEST).", "",
          "# Section 2: Portfolio Implementation", "",
          "## 2.1 Holdings at $300,000 (required table)", "",
          "Copy `outputs/portfolio/final_report_holdings_table.md` (26 holdings plus cash, total $300,000.00 and 100.00%; amounts at "
          "the prices paid, cash = the remainder). Rebuild: `python tools/portfolio_value.py --report-table`.", "",
          "## 2.2 Allocation by sleeve (Figure 1)", ""]
    L += table(["Sleeve", "Holdings", "Amount", "Share", "Plan target (structure model v4, Trading Notes)"],
               [(s, S["counts"][s], money(S["sleeves"][s]), pct(S["sleeves"][s] / ACCOUNT),
                 {"Treasury ladder": "33.6%", "Core ETFs": "17.1% (VOO 70% / VXUS 30%)", "Sector tilts": "9.5% (XLI 3.0, XLK 1.5, XLV 2.5, XLF 2.5)",
                  "Individual stocks": "39.8%", "Cash": "-"}[s]) for s in SLEEVE_ORDER])
    bonds = (S["sleeves"]["Treasury ladder"] + S["sleeves"]["Cash"]) / ACCOUNT
    L += ["", f"**Against the IPS itself:** the IPS states a 1:2 ratio of bonds to stocks once the 2028 contribution is in. Table 1 holds "
          f"{pct(bonds)} in the ladder and cash and {pct(1 - bonds)} in stocks and funds: met. The sleeve targets (17.1% / 9.5% / 39.8%) are "
          "the team's trade plan, not IPS numbers; the IPS's 2% worst-year rule covers each stock and each sector fund (sector funds: "
          "XLI 1.16%, XLK 0.63%, XLV 0.58%, XLF 1.37% of the account in their worst year, `docs/trading_notes_etfs.md`).", "",
          f"**Why the stocks are {100 * (0.398 - S['sleeves']['Individual stocks'] / ACCOUNT):.1f} points under the plan's target and the core funds "
          f"{100 * (S['sleeves']['Core ETFs'] / ACCOUNT - 0.171):.1f} above (trade record, `docs/trade_list_2026-11-05.md`):**", "",
          "- Samsung (planned, up to $14,664) could not be bought: on 5-6 Nov WInS's Korean price did not update (it showed the previous close "
          "of KRW 201,500 all session while the market traded near 189,000), and the order did not fill. Pat split that money between VOO "
          "(+11 shares) and VXUS (+95 shares) on 6 Nov. Pat, 6 Nov: record the WInS data problem in the report.",
          "- Prices had risen above the 3 Nov closes, so share counts were cut to keep each position under its loss-budget maximum.",
          "- WInS did not execute the Amsterdam and Xetra orders for Wolters Kluwer and adidas (stale quotes), so they were bought as US "
          "over-the-counter ADRs (WTKWY, ADDYY). OTC ADRs are allowed (Pat, 4 Dec).", "",
          "## 2.3 Diversification", ""]
    L += table(["Measure", "Value", "Note"], [
        ("Holdings (excluding cash)", len([h for h in H if h["sleeve"] != "Cash"]), "10 stocks, 6 equity ETFs, 5 iBond ETFs, 5 Treasury bonds"),
        ("Herfindahl index (sum of squared weights)", f"{S['hhi']:.4f}", "M04 spec: HHI = sum of w squared"),
        ("Effective number of holdings (1 / HHI)", f"{S['n_eff']:.1f}", "Counts each ETF as one holding; look-through below"),
        ("Largest holding", f"{S['top'][0]['ticker']} {pct(S['top'][0]['amount'] / ACCOUNT)}", "Core S&P 500 fund"),
        ("Largest single stock", f"Wolters Kluwer {pct(a['WTKWY'] / ACCOUNT)}", "Every stock is below 5% of the account"),
        ("Five largest holdings together", pct(sum(h["amount"] for h in S["top"][:5]) / ACCOUNT), ", ".join(h["ticker"] for h in S["top"][:5])),
        ("Countries of the ten stocks", "7", "United States 4, Taiwan, Netherlands, Canada, China, Germany, France")])
    L += ["", f"### Look-through exposure (whole account; RESEARCH weights: {LOOK_SRC})", "",
          "**By region** (Treasuries and cash are United States; stocks by headquarters, FTSE grouping):", ""]
    L += table(["Region", "Amount", "Share of $300,000"], [(k, money(v), pct(v / ACCOUNT)) for k, v in sorted(S["region"].items(), key=lambda x: -x[1])])
    L += ["", f"**By sector, equities only** (core, tilts and stocks = {money(S['equity'])}; VOO by its sector weights, tilts and stocks by GICS sector):", ""]
    L += table(["Sector", "Amount", "Share of equities", "Share of $300,000"],
               [(k, money(v), pct(v / S["equity"]), pct(v / ACCOUNT)) for k, v in sorted(S["sector"].items(), key=lambda x: -x[1]) if v > 0])
    nv = sum(S["nvda"].values())
    tw = sum(S["taiwan"].values())
    L += ["", "**Concentrations that cross sleeves:**", ""]
    L += table(["Exposure", "Parts", "Total", "Share of $300,000"],
               [("Nvidia", "; ".join(f"{k} {money(v)}" for k, v in S["nvda"].items()), money(nv), pct(nv / ACCOUNT)),
                ("Taiwan", "; ".join(f"{k} {money(v)}" for k, v in S["taiwan"].items()), money(tw), pct(tw / ACCOUNT))]
               + [(f"Stocks: {k}", ", ".join(t for t in STOCK if groups_from_file()[t] == k), money(v), pct(v / ACCOUNT)) for k, v in S["ai"].items()])
    L += ["", "## 2.4 Risk: where the money is and where the risk comes from (Figure 6; M04, TEST)", "",
          "Variance share_i = w_i (Sigma w)_i / w' Sigma w (M04 spec), from 60 monthly USD returns (Nov 2021-Oct 2026). The Treasury ladder "
          "is represented by IEF (ASSUMPTION: a ladder held to maturity swings less than IEF's price) and cash by BIL; the ten stocks are "
          "one sleeve at their 6 Nov weights.", ""]
    L += table(["Sleeve", "Share of money", "Share of risk"], [(s, pct(m), pct(r)) for s, (m, r) in rs.items()])
    L += ["", f"Whole-account volatility over the 60 months: {pct(vol)} a year (TEST). Diagnostic only: our sizes come from the floor "
          "rule and the 2% worst-year loss budget, not from this calculation.", "",
          "## 2.5 Each stock against its sector (the 2023 winner's checks, as an evaluation; 17 Nov, TEST)", "",
          "Alpha and beta: 60 monthly USD returns vs ACWI, T-bill adjusted; compared with the holding's iShares global sector ETF "
          "(`tools/refined_screen.py`). Value / price re-tested at 17 Nov Yahoo prices with the Round 2 method. Our holdings were "
          "chosen on 3-5 Nov with the Round 2 tests; the beta rule came on 17 Nov, so this table evaluates them, it did not select them.", ""]
    rows = []
    for t, (iso, sec, sid, _) in STOCK.items():
        r = sc[sid]
        g = cg[iso]
        rows.append((t, f"{COUNTRY[iso]} ({g['grade']}{'*' if g['provisional'] == 'yes' else ''})", sec, f"{float(r['alpha']):.1f}%",
                     f"{float(r['beta']):.2f}", f"{r['etf']}: {float(r['etf_alpha']):.1f}% / {float(r['etf_beta']):.2f}",
                     "yes" if r["alpha_above"] == "True" else "no", "yes" if r["beta_below"] == "True" else "no",
                     f"{r['r_b1']} / {r['r_5y']} / {r['r_full']}", r["updown"]))
    L += table(["Stock", "Country (grade)", "GICS sector", "Alpha", "Beta", "Sector ETF alpha / beta", "Alpha above", "Beta below",
                "Value / price at beta 1, 5-year, full history", "Upside / downside"], rows)
    n_beta = sum(1 for r in rows if r[7] == "yes")
    n_both = sum(1 for r in rows if r[6] == "yes" and r[7] == "yes")
    L += ["", f"Beta below the sector ETF: {n_beta} of 10; alpha above and beta below (the winner's rule): {n_both} of 10. "
          "* = provisional grade (a criterion MISSING).", "",
          "## 2.6 Country grades (student judgment criteria, World Bank WGI, inflation, Gini, S&P rating; 17 Nov)", ""]
    L += table(["Country", "Score", "Grade", "Political stability", "Regulatory quality", "Inflation", "Gini", "S&P rating", "Missing"],
               [(COUNTRY[i], cg[i]["score"], cg[i]["grade"], f"{float(cg[i]['pol_stab']):.0f}", f"{float(cg[i]['reg_quality']):.0f}",
                 (f"{float(cg[i]['inflation']):.1f}%" if cg[i]["inflation"] else "MISSING"), cg[i]["gini"] or "MISSING", cg[i]["rating"],
                 cg[i]["missing"] or "-") for i in COUNTRY])
    fr_txt = (ROOT / "outputs/m04/frontier_summary.md").read_text().split("### Whole portfolio (bonds included)")[1].split("|")[0].strip()
    L += ["", "## 2.7 Efficient frontier diagnostic (Figure 7; `outputs/m04/frontier_summary.md`, TEST)", "",
          "60 months, whole portfolio:", "", fr_txt, "",
          "Use as evidence that weights were not set by an optimizer (the resampled best-Sharpe weights swing widely), never as a reason to resize.", "",
          "## 2.8 One stock in depth: Wolters Kluwer (WKL.AS, held as the WTKWY ADR)", "",
          "From `outputs/M03_Valuation_WKL.AS.md` and `outputs/round2/Round2_scorecard_wave3_g3.md` (30 Oct, in euros; TEST). Alternative: "
          "Euronet (3.32x, passes every test, but a value three times the price invites questions).", ""]
    L += table(["Step", "Result"], [
        ("Screen (M12, research filter)", "12th of 19 in exchanges and data (not top 2; a written reason is needed)"),
        ("Earnings check", "Operating income 1,503 = IFRS 1,735 less the 232 FRR disposal gain (found by the 4 Nov red-flag check)"),
        ("DCF (FCFF at WACC)", "WACC 7.31%, terminal growth 1.4% (euro), enterprise value 28,131m, terminal value 57% of it"),
        ("Equity bridge", "+ cash 932m, - debt 4,754m = equity 24,309m; value 107.14 per share vs price 87.00 = 1.23x"),
        ("At the measured betas", "5-year beta 0.59: 1.77x; full-history beta 0.85 (274 months): 1.39x; on reported cash flow 1.31x"),
        ("Reverse DCF", "The price matches if revenue growth is 2.3 points lower every year than the consensus path"),
        ("Bear case (DRAFT: growth halved, margin x 0.8)", "73.45 (0.84x): upside +23% / downside -16% = 1.49"),
        ("Red flags", "Piotroski 6/9; Beneish -2.71 (below -1.78: no manipulation flag)"),
        ("Size", "Worst calendar year 2008 -40.2%: max position $14,924 under the 2% rule; held $14,801 (4.9%)"),
        ("Sensitivity grids", "WACC x terminal growth and WACC x margin tables in the M03 report (copy as a small table)")])
    L += ["", "## 2.9 The Treasury ladder in WInS (which payment year each holding is matched to)", ""]
    L += table(["Holding", "Amount at $300,000", "Matched to the payment at the start of"],
               [(h["name"], money(h["amount"]), LADDER_YEAR[h["ticker"]]) for h in sorted(
                   [h for h in H if h["ticker"] in LADDER_YEAR], key=lambda h: LADDER_YEAR[h["ticker"]])])
    L += ["", f"Ladder total {money(S['sleeves']['Treasury ladder'])}; bought 8 Oct 2026 for $100,879.41 including $175 commissions; "
          "blended locked-in yield 5.2423% (RESEARCH, structure model v4 Bond_Ladder). Fund yields are estimates.", "",
          "## 2.10 Each stock against the IPS tests (Round 2 scorecards, RESEARCH/TEST)", ""]
    tests = [(t, m12, top2, mx, a[t], a[t] - mx) for t, m12, top2, mx in TESTS]
    L += table(["Stock", "M12 rank in its group", "Top two", "Maximum position (2% rule)", "Held (Table 1)", "Within the budget"],
               [(t, m12, top2, money(mx), money(h), "yes" if d <= 0 else f"no: {money(d)} over") for t, m12, top2, mx, h, d in tests])
    L += ["", f"M12 was a research filter, not a pass mark: {sum(1 for x in tests if x[2] == 'yes')} of the 10 holdings were in their group's top two "
          "(Pat, 3 Nov: the top two is a guide; wave 3 names were chosen for low valuations). Every holding passed the binding tests: "
          "value above price at all three betas, and upside/downside of at least 1.0. Deckers is $2 over its maximum at the price paid "
          "(97 shares x $87.35); every other position is inside its loss budget.", "",
          "Deckers as the in-depth example (passes every test): M12 1st of 13 (32/32 variants); value 1.54 / 1.46 / 1.60 x price (beta 1.0, "
          "5-year 1.10, full history 0.94); bear case 1.11 x price (no downside in the draft bear); Piotroski 5/9, Beneish -2.62; worst "
          "year 1998 -70.8%; passes our beta rule and the winner's alpha rule (alpha +0.6% vs -0.6%, beta 1.08 vs 1.22); management grade 3.50.", "",
          "# Section 3: Integrated Recommendation and Reflection", "",
          "All projections: Laura's plan of $300,000 at the start of 2027 and $150,000 at the start of 2028 (CASE); ten nominal $50,000 "
          "payments at the start of 2033-2042 (CASE); WInS gains and losses are never added (competition rule). Floor rule (Option 3): "
          "stocks = 2 x (wealth - floor), at most 100%, the rest earning the 5.24% ladder yield, rebalanced yearly (ASSUMPTION/student "
          "judgment). M07 block bootstrap: 5-year blocks of S&P 500 years, mean set to M02 BASE 6.95%. **Every one of the 7,396 equally likely "
          "six-year paths is evaluated (`m07/exact.py`), so the figures have no sampling error;** M07's 10,000-path Monte Carlo sample "
          "(`outputs/m07/M07_summary.md`) agrees within sampling error (90% minimum $48,498 sampled, $47,098 exact). 'At least X (90%)' "
          "means 90% or more of the paths give X or more (TEST). **Headline history (Pat, "
          "4 Dec): 1940-2025, the Great Depression excluded**; the 1928-2025 run appears only as a sensitivity.", "",
          "## 3.1 The commitment and the reserve (Figures 2 and 5)", ""]
    L += table(["Fact", "Value", "Label"], [
        ("Reserve needed at the start of 2033 (present value of ten $50,000 payments at 5.24%)", money(reserve), "TEST (M05/M07)"),
        ("Floor at the start of 2027 / 2028", "$295,620 / $311,111", "TEST"),
        ("One-year stock fall that breaks the floor (breach point, m = 2)", "-47.4%", "TEST"),
        ("Worst S&P 500 year 1928-2025 / since 1940", "-43.8% (1931) / -36.6% (2008: -36.55%)", "RESEARCH"),
        ("All ten payments fully funded (headline, 1940-2025)", pct(st[(1940, 'share_1.00')]['funded'], 2), "TEST"),
        ("Sensitivity: with the Great Depression (1928-2025)", pct(st[(1928, 'share_1.00')]['funded'], 2), "TEST"),
        ("Last payment (2042) leaves the reserve at", money(run[-1][2]), "TEST (rounding)")])
    L += ["", "Reserve run-off (Figure 5):", ""]
    L += table(["Year", "Reserve before payment", "Payment", "After payment"], [(y, money(b), money(PAY), money(max(a_, 0))) for y, b, a_ in run])
    L += ["", "Wealth at the start of each year (Figure 2; 1940-2025 history):", ""]
    fan = m07_fan(1940)
    L += table(["Year", "10th percentile", "Median", "90th percentile", "Floor"],
               [(int(r["year"]), money(r["p10"]), money(r["p50"]), money(r["p90"]), money(r["floor"])) for r in fan])
    med = st[(1940, "share_1.00")]["q"][50]
    import m07.exact as mx
    hc = mx.holdback_cover()
    g0q = st[(1940, "share_1.00")]["q"]
    p50k = mx.share_at_least(exact(1940)["left"], 50_000)
    bal50k = mx.balance_for_minimum(1940, 50_000, 0.95)
    bal50k_share = mx.share_at_least(exact(1940)["w31"], bal50k)
    L += ["", "## 3.2 The facility contribution and the hold-back (Figure 3; 1940-2025 history)", "",
          "*Explanation for the team's understanding; write it in your own words.*", "",
          "**What the hold-back is.** The case puts the reserve first: at the start of 2033 the plan forms the full reserve "
          f"({money(reserve)}, which covers all ten payments; the first $50,000 is paid from it at once), and only then decides the "
          "facility contribution. What remains is the leftover: wealth less the reserve, with nothing else subtracted. "
          "The hold-back is the share of the leftover the team chooses not to contribute in 2033; it stays invested for Laura. It never "
          "comes out of the reserve and it is not spent: it is a buffer that is still there if something the model leaves out goes wrong.", "",
          "**What it protects against (facts):**", "",
          "- The part of the reserve that is not yet in Treasuries is bought in January 2033 at that day's yields. Under the floor rule "
          "the plan holds fewer bonds than the floor while the cushion is positive (bonds = floor - cushion): on a median path about "
          "$204,000, half of the reserve, is in Treasuries before 2033 and the rest comes from selling stocks. The model prices the "
          "whole reserve at 5.24% (ASSUMPTION). If the WHOLE reserve had to be bought at a lower yield it would cost (an upper bound):", ""]
    L += table(["Bond yield in 2033", "Cost of the ten payments at the start of 2033", "Extra vs 5.24%"],
               [(pct(y, 2), money(reserve_at(y)), money(reserve_at(y) - reserve_at(RATE))) for y in (RATE, 0.045, 0.04, 0.035, 0.03)])
    L += ["", "- The headline model uses the S&P 500 as the stock sleeve; our holdings have about the same beta (0.98) but add their own "
          "swings (own volatility 7.5% a year), so real outcomes are wider (3.9).",
          "- Trading costs, a facility cost overrun, or a change in Laura's plans are not in the model.",
          "- A smaller 2033 promise than the typical outcome makes the number given to co-sponsors more likely to be met.", "",
          "**What it costs:** each dollar held back is a dollar not contributed in 2033 (it stays Laura's; nothing is lost).", ""]
    rows = []
    for sh, hb in (("share_1.00", "0%"), ("share_0.90", "10%"), ("share_0.80", "20%")):
        g = st[(1940, sh)]
        rows.append((hb, money(g["q"][5]), money(g["q"][10]), money(g["q"][50]), money(g["q"][90]), money(med - g["q"][50]), pct(g["funded"], 2)))
    L += table(["Hold-back", "Contribution: at least (95%)", "At least (90%)", "Median", "90th percentile",
                "Kept back on a median path", "Payments funded"], rows)
    L += ["", f"For scale: a 10% hold-back keeps about {money(med * 0.1)} on a median path, close to the extra "
          f"{money(reserve_at(0.04) - reserve_at(RATE))} the reserve would cost at most if 2033 yields were 4.00% instead of 5.24%. "
          "The hold-back level is the team's student judgment.", "",
          "**What each level covers if yields in January 2033 are below the 5.24% the model assumes (`m07.exact.holdback_cover`, TEST).** "
          f"On a median path {money(hc['bonds_p50'])} of the reserve is already in Treasuries when 2033 starts and {money(hc['buy_p50'])} is "
          "bought that January. ASSUMPTION: the part bought then costs more in the same proportion as the whole reserve would. A path is "
          "'covered' when the hold-back is at least the extra cost.", ""]
    L += table(["Yield in January 2033", "Extra cost of the part bought then", "Median extra cost", "Covered by a 5% hold-back",
                "Covered by 10%", "Covered by 20%", "Reserve itself short"],
               [(pct(y, 2), f"+{pct(v['factor'], 2)}", money(v["extra_p50"]), *(f"{pct(v['cover'][h])} of paths" for h in (0.05, 0.10, 0.20)),
                 f"{pct(v['short'], 2)} of paths") for y, v in hc["yields"].items()])
    L += ["", f"Reading: a 10% hold-back covers a fall in yields to 4.00% in {pct(hc['yields'][0.04]['cover'][0.10])} of paths (about 19 in 20, "
          f"the same standard as the 95% minimum); a 20% hold-back covers a fall to 3.00% in {pct(hc['yields'][0.03]['cover'][0.20])}; a 5% hold-back "
          f"covers 4.00% in only {pct(hc['yields'][0.04]['cover'][0.05])}. The paths no hold-back covers are those with a crash in 2032, where "
          "the leftover is small. In no path does the extra cost exceed the whole leftover, so the reserve itself is completed even at 3.00%. "
          "For reference, the 10-year Treasury yield was 4.94% on 30 Oct 2026 and the ladder's locked-in yield is 5.24%.", "",
          "## 3.3 The 2031 range by market case (Figure 4; 1940-2025 history)", "",
          "Form (Pat, 4 Dec): the amount is decided in 2031, so the report gives a credible range now: a minimum at **95% confidence** "
          "(19 in 20 paths give at least this much), the median, and an upper end (the 90th percentile), for weak, typical and strong "
          "markets to 2031. The IPS says the same: 'In 2031, Laura Gao gives co-sponsors a range based on good and bad market cases for "
          "the 2033 cushion.'", "",
          f"**A. Seen from today (paths from 2027, no hold-back):** at least {money(g0q[5])} with 95% confidence; median {money(g0q[50])}; "
          f"upper end (90th percentile) {money(g0q[90])}. **'At least $50,000 with 95% confidence' is not supported from today:** "
          f"{pct(p50k, 2)} of the paths leave $50,000 or more (about 9 in 10). It is supported from 2031 once the balance is at least "
          f"{money(bal50k)}, which {pct(bal50k_share, 1)} of the paths reach, the typical case included (table B).", "",
          "**B. Seen from the start of 2031, once the balance is known (no hold-back; a 10% hold-back = 90% of each number):**", ""]
    L += table(["2031 state", "Balance at the start of 2031", "Payments funded", "At least (95%)", "At least (90%)", "Median", "90th percentile"],
               [(c["name"], money(c["balance"]), pct(c["funded"], 2), money(c["q"][5]), money(c["q"][10]), money(c["q"][50]),
                 money(c["q"][90])) for c in cond])
    s28 = st[(1928, "share_1.00")]["q"]
    L += ["", "In 2031 the team reports the row matching Laura's actual balance; table B shows how much the range depends on "
          "markets between now and 2031. Basis: the S&P 500 index as the stock sleeve (3.9 shows our holdings as a sensitivity).", "",
          f"Sensitivity, not the headline (with the Great Depression, 1928-2025, seen from 2027, no hold-back): payments funded "
          f"{pct(st[(1928, 'share_1.00')]['funded'], 2)}; at least {money(s28[10])} (90%) or {money(s28[5])} (95%).", "",
          "## 3.4 Stress tests (Figure 8; deterministic, the same under both histories)", ""]
    L += table(["Replay", "Wealth at the start of 2033", "All payments funded", "Leftover in 2033", "vs no crash"], replays)
    L += ["", "Lognormal cross-check (M02 BASE 6.95%, volatility 17.8%): payments funded 100.00%; leftover middle 80% $65,273 to "
          "$475,387, median $187,876 (M07).", "",
          "## 3.4b Method check: GARCH and regime-switching volatility models (`python -m m07.vol`, TEST, 4 Dec)", "",
          "Why: the bootstrap can only replay years that happened; no year of 1940-2025, shifted to our base case, is below the -47.4% "
          "breach point, which is why it shows 100.00%. Two standard volatility models can produce years that are not in the sample, with "
          "volatility that comes in clusters: a GJR-GARCH(1,1) model with Student-t shocks (Bollerslev, 1986; Glosten et al., 1993) and a "
          "two-state regime-switching model (Hamilton, 1989). Both are fitted to monthly S&P 500 index data (Yahoo, RESEARCH), given the "
          "same average (6.95%) and the same volatility of a year as the bootstrap, and run through the same floor rule; 200,000 paths each.", ""]
    vm = json.loads((ROOT / "outputs/m07/M07_vol_models.json").read_text())
    for start, lab in (("1940", "1940-2025 (headline)"), ("1928", "1928-2025 (with the Great Depression, sensitivity)")):
        L += [f"**{lab}:**", ""]
        L += table(["Method", "All payments funded", "2033 leftover: at least (95%)", "Median", "90th percentile", "Paths with a year below -47.4%"],
                   [(n, pct(s["funded"], 2), money(s["q5"]), money(s["q50"]), money(s["q90"]), pct(s["path_breach"], 2)) for n, s in vm[start]["results"].items()])
        L += [""]
    hd = vm["holdings"]
    short = {"Block bootstrap (M07, every path)": "Bootstrap", "GJR-GARCH(1,1), Student-t": "GARCH", "Two regimes (calm / turbulent)": "Two regimes"}
    L += ["**With our actual portfolio (Pat, 4 Dec; 1940-2025).** The market follows each method; our holdings follow the market as in "
          f"3.9 (beta {hd['beta_A']:.2f} and own volatility {pct(hd['sigma_A'])} for today's holdings; {hd['beta_B5']:.2f} and {pct(hd['sigma_B5'])} "
          "once the five 2028 names take a third of the stock sleeve; no alpha; Table 1's mix in 2027, then the floor rule). The bootstrap "
          "rows are the report's Table 2.", ""]
    L += table(["Stock sleeve", "Method", "All payments funded", "2033 leftover: at least (95%)", "Median", "90th percentile"],
               [(name, short[m], pct(s["funded"], 2), money(s["q5"]), money(s["q50"]), money(s["q90"])) for name, rows in hd["rows"].items() for m, s in rows.items()])
    cell = lambda s: f"{pct(s['funded'], 2)}, at least {money(s['q5'])}"
    L += ["", "Harder cases for our holdings (payments funded, and the 95% minimum):", ""]
    L += table(["Stock sleeve", "Case", "Bootstrap", "GARCH", "Two regimes"],
               [(name, "Own swings grow with market volatility in that year (ASSUMPTION)", "-", *(cell(s) for s in rows.values()))
                for name, rows in hd["own_swings_with_market"].items() if name != "S&P 500 index"]
               + [(name, f"Beta and own swings measured over {hd['months15']} months (Feb 2011-Oct 2026) instead of 60", *(cell(s) for s in rows.values()))
                  for name, rows in hd["measured_15_years"].items()])
    L += ["", f"Over the 15 years our holdings' own swings were {pct(hd['sigma_A15'])} a year (beta {hd['beta_A15']:.2f}) against {pct(hd['sigma_A'])} "
          f"over the last 60 months; with the five names {pct(hd['sigma_B515'])} (beta {hd['beta_B515']:.2f}). That window applies today's weights "
          "backwards (ASSUMPTION) and includes the holdings' wilder past, so it is a harder case, not a better estimate. A GARCH model fitted "
          "directly to our mix's own 189 months was also tried: the fit stops at the edge of its allowed range (too few months, no 2008), "
          "so it is not simulated (`outputs/m07/M07_vol_models_summary.md`).", ""]
    g, h = vm["1940"]["gjr"], vm["1940"]["hmm"]
    L += [f"Fitted on 1940-2025: a volatility shock halves in about {g['half_life']:.0f} months and falls raise volatility more than rises "
          f"(GARCH); {pct(h['share_turbulent'], 0)} of months are 'turbulent' (volatility {pct(h['sd'][1] * 12 ** 0.5)} a year against "
          f"{pct(h['sd'][0] * 12 ** 0.5)} in calm months) and a turbulent spell lasts about {h['months_turbulent']:.0f} months (regimes).", "",
          "Reading: (1) the fair statement of the payment risk is 'about 99.5% to 100%, depending on the method', not a flat 100%; the "
          "unfunded paths are the ones with a single year below -47.4%. (2) The co-sponsor range does not depend on the method: the medians "
          "are within about $7,000 of each other and the models' 95% minimums are above the bootstrap's, so the bootstrap range is the "
          "cautious one. (3) With our actual holdings the three methods agree: about 98.7% to 99.2% funded with today's holdings and about "
          "99.8% once the five 2028 names are in. (4) What moves the result more than the method is how the holdings' own swings are "
          "measured: on the 15-year measurement today's holdings fund about 97.0% to 98.1% and with the five names about 99.0% to 99.3%. "
          "Limits: fitted parameters are estimates; yearly rebalancing; one index. Full output: `outputs/m07/M07_vol_models_summary.md`.", "",
          "## 3.5 Numbers the co-sponsor language needs (the team writes the language)", ""]
    g0 = st[(1940, "share_1.00")]["q"]
    L += table(["Item", "Where it is"], [
        ("The reserve is formed first and fully: $401,623 at the start of 2033", "3.1"),
        ("All ten payments funded in 100.00% of simulated paths (1940-2025 history)", "3.1"),
        ("The range by 2031 market case: minimum at 95% confidence, median, upper end; and the hold-back", "3.2 and 3.3"),
        (f"What a typical path leaves (median about {money(g0[50])}) and what a weak one leaves", "3.2"),
        ("What could move it: a crash just before 2033 (dot-com replay -77%, 2008 replay -80%)", "3.4"),
        ("When the number is firm: the 2031 review, then the reserve formed in January 2033", "Case timeline")])
    L += ["", "## 3.6 Assumptions, uncertainties, limitations (facts to cite)", "",
          "- Returns: M02 LOW 5.64%, BASE 6.95%, HIGH 7.48% a year (ASSUMPTION, M02 v1.0-DRAFT); bootstrap of S&P 500 total returns "
          "1928-2025 (Damodaran 1928-2018, S&P via YCharts 2019-2025; RESEARCH).",
          "- The headline model uses the S&P 500 as the stock sleeve, not our ten stocks plus ETFs. Our sleeve's measured beta is 0.98, "
          "but its own volatility (7.5% a year) widens the outcomes: funding 98.74% instead of 100.00% (3.9).",
          "- Bond yield locked at 5.24% (RESEARCH); the 2028 contribution is invested at 2028 yields, which are unknown (ASSUMPTION: the same).",
          "- Payments are nominal: inflation reduces their real value but not the dollars owed (CASE).",
          "- Yearly rebalancing; a fall of more than 47.4% within one year breaks the floor (TEST).",
          "- Fees: the stock return assumption is net of a 0.03% core-fund fee (M02 A-06). The iBonds funds' fee (about 0.07%; check "
          "whether the 5.24% blended yield is after it), the sector funds' and VXUS's fees and all trading costs are not modelled separately.",
          "- Taxes are not modelled: the case does not say whether Laura's money is taxable.",
          "- Data: Yahoo Finance prices and statements, consensus from secondary sources, some grades provisional (MISSING criteria).", "",
          "## 3.7 What to monitor as 2031 and 2033 approach (facts; the team sets any limits as student judgments)", "",
          "- Wealth against the floor each January (the floor path is in 3.1); the cushion = wealth - floor.",
          "- Treasury yields when the 2028 contribution is invested and when the reserve is formed (the 5.24% lock covers the WInS ladder only).",
          "- Each stock's red flags (Piotroski, Beneish), worst-year loss vs its 2% budget, and the value tests at each review.",
          "- Concentrations: Nvidia (direct + VOO + XLK) and Taiwan (MediaTek + VXUS) from 2.3.",
          "- The ladder matches 2033-2042 maturities: replace a maturing holding only with the same payment year.", "",
          "## 3.8 Investing the 2028 contribution (in the text only; Table 1 shows the WInS holdings)", ""]
    sp = json.loads((ROOT / "outputs/m07/M07_holdings_2028_split.json").read_text())
    L += ["Pat (4 Dec): the report says the team plans to invest the 2028 contribution in the finalists; they are not added to Table 1.", "",
          "- Table 1 is the plan's target mix (structure model v4, WInS_Plan: set for the start of 2028 after both contributions, "
          "m = 2) scaled to the $300,000 account. The simulations give the same answer whether the 2027 money is held in that mix or "
          "under the year-by-year rule (3.9, rows 1-2), so the report does not need to say how the 2027 money is split.",
          f"- **Not all of the $150,000 can go to stocks under the IPS rule.** Stocks = 2 x cushion puts about {money(sp['stock_p50'])} of it into "
          f"stocks on a median path ({money(sp['stock_p10'])} after a weak 2027, {money(sp['stock_p90'])} after a strong one) and the rest, about "
          f"{money(150000 - sp['stock_p50'])}, into the Treasury ladder. Write 'the stock part of the 2028 contribution'.",
          "- The 12 finalists (`docs/finalists_2026-11-19.md`): pass both strategies ACGL, CI, DECK (already held in WInS), EG, LDOS, "
          "TMUS, VICI; pass ours only CMCSA, EXE, FISV, LULU, O. All 12 are on WInS and priced above $5 (checked 19 Nov), as the "
          "contribution rules require.",
          f"- After the management grades (3.10): 9 pass. Deckers is already held at its loss-budget maximum. **Pat (4 Dec): the stock part "
          f"of the 2028 contribution goes to the {len(sp['new_both'])} names that pass every check** (our beta rule, the winner's alpha rule, the "
          f"value tests and the management grade): {', '.join(sp['new_both'])}. Not bought: "
          f"{', '.join(t for t in sp['new'] if t not in sp['new_both'])} (pass the grade but not the alpha rule); EG (passes both rules, fails the "
          "grade); CMCSA and FISV (fail the grade).",
          f"- Sizes on a median path (equal positions, each at or below its 2% worst-year maximum; the budget at the plan's 2028 scale is "
          f"{money(sp['budget_2pct'])}, {sp['budget_2pct'] / 6000:.2f} x the $6,000 used in WInS): "
          + ", ".join(f"{t} {money(v)}" for t, v in sp["sized"]["sizes"].items())
          + f". Cigna and Arch are held at their maximums; no position is above {max(sp['sized']['sizes'].values()) / sp['wealth_2028_median']:.1%} "
          "of the plan's value. Actual sizes are set in 2028 from the balance then.",
          f"- Check: with these sizes instead of equal weights the simulation gives {pct(sp['sized']['funded'], 2)} funded and at least "
          f"{money(sp['sized']['q5'])} (95%), against the equal-weight row reported in 3.9. If Wharton answered the advisor's questions on "
          "extra investments and position sizes, follow that answer.", ""]
    hs = (ROOT / "outputs/m07/M07_holdings_summary.md").read_text()
    L += ["## 3.9 Laura's plan simulated with our actual holdings (`python -m m07.holdings`, TEST; Pat 4 Dec)", "",
          "The same 7,396 market paths (1940-2025), each with 4 draws of the sleeves' own shocks, with each risky sleeve = T-bill + beta x (market - T-bill) + its own shock; "
          "no alpha assumed. 2027 held like Table 1, the floor rule (m = 2) from 2028; the 2028 additions take one third of the "
          "stock sleeve, equally weighted (ASSUMPTION until sizes are set). Full method: `m07/holdings.py`.", "",
          hs.split("## The sleeves")[1].split("## Reading the runs")[0].replace("(60 monthly USD returns vs SPY, Nov 2021-Oct 2026)",
                                                                                  "**Sleeves** (60 monthly USD returns vs SPY, Nov 2021-Oct 2026):")
          .replace("## Results", "**Results:**").strip(), "",
          "Reading: holding Table 1's mix in 2027 changes little against following the floor rule from the first day (rows 1-2 for "
          "the index, row 3 vs the last row for our holdings); our holdings' own swings cost about 1.3 points of funding against the "
          "index; the new names, with lower betas, recover most of it and raise the minimums. **The plan (Pat, 4 Dec) is the row with the "
          "5 names that also pass the alpha rule**; the row with all 8 graded names is the comparison (funding within 0.02 points).", ""]
    gr = {r["ticker"]: [int(r[k]) for k in ("capital_allocation", "guidance_record", "governance", "controversies")] + [r["evidence"].split("/")[-1].split(" ")[0]]
          for r in csv.DictReader(open(ROOT / "inputs/screen/management_grades.csv")) if r["capital_allocation"]}
    L += ["## 3.10 Management grades of the 12 finalists (the team's, 4 Dec; `inputs/screen/management_grades.csv`)", ""]
    L += table(["Company", "Capital allocation", "Guidance record", "Governance", "Controversies", "Average", "Pass (3.0, student judgment)", "Grader file"],
               [(t, *g[:4], f"{sum(g[:4]) / 4:.2f}", "PASS" if sum(g[:4]) / 4 >= 3 else "fail", g[4]) for t, g in sorted(gr.items(), key=lambda x: -sum(x[1][:4]))])
    L += ["", "Flags: Leidos controversies 2 (open DOJ criminal investigation); T-Mobile and Comcast governance 2 (controlling holders); "
          "Fiserv guidance 1 (FY2025 cut); Everest capital allocation and guidance 2.", "",
          "**The three names graded as 'no company guidance' (Pat, 4 Dec: the guidance exists; looked up 4 Dec; RESEARCH from call "
          "transcripts and summaries, so check the companies' own releases before citing):**", "",
          "- **Arch (graded 5 on analyst beats):** gives yearly ranges, not EPS. For 2025: catastrophe load 7-8% of net earned premium, tax "
          "rate 16-18%. Outcome: 2025 tax rate 14.9% (better than guided, helped by a one-off 1.4-point benefit); the 2025 catastrophe load "
          "against its range is MISSING. For 2026: the same two ranges, a reinsurance expense ratio of 3.9-4.5% and corporate expenses of $80-90m.",
          "- **Everest (graded 2):** its 2024-2026 targets (total shareholder return above 17%, group combined ratio 89-91%) were missed: the "
          "2024 combined ratio was 102.3% after the Q4 2024 reserve charge. Management then set 'mid-teens total shareholder return over the "
          "cycle' and stopped giving detailed guidance. Outcome since: 13.1% for 2025; 14.2% annualized at Q3 2026, with about $268m of "
          "unfavorable reserve development in that quarter.",
          "- **Comcast (graded 3):** no numeric company-wide guidance; directional statements only: Peacock losses to 'meaningfully improve' "
          "in 2026 ($552m in Q4 2025, $432m in Q1 2026); profit pressure until the second half of 2026; buybacks paused from Q3 2026 until "
          "the separation planned for mid-2027.",
          "- **Effect on the pass list (our reading against the team's scale; the graders decide):** Arch passes at any guidance grade. "
          "Everest and Comcast each pass only with a guidance grade of 4, and the scale's 5 is 'met or beat its own guidance nearly every "
          "quarter', its 1 'repeated misses or large guidance cuts'. The pass list is unchanged unless a grader raises one of them. Under the "
          "2028 rule (both rules and the grade) only Everest would then be bought: Comcast does not pass the alpha rule."]
    L += [f"- **Rerun if Everest were raised (`m07/holdings.py`, TEST):** {r[2]} funded, at least {r[3]} (95%), median {r[5]}, against the plan's row in 3.9."
          for r in ([c.strip() for c in l.strip().strip("|").split("|")] for l in hs.splitlines() if l.startswith("| Plus Everest"))]
    L += ["- Sources: Arch Q4 2025 call (fool.com transcript, 10 Feb 2026) and Q4 2024 summary (quartr.com); Everest Q3 2024 and Q3 2026 "
          "summaries (quartr.com), Q4 2024 release (nasdaq.com), Q3 2026 release (cityam.com); Comcast Q4 2025 call (fool.com transcript, "
          "29 Jan 2026), Q3 2026 release (finviz.com).", "",
          "# Format checklist (from the instructions)", "",
          "- 9-12 pages excluding references: title page 1, Section 2 2-3 pages, Section 3 6-8 pages.",
          "- Title page: team name, member names, the advisor's first and last name, WInS username.",
          "- Times New Roman 12, double-spaced (tables and graphics may be single-spaced), 1-inch margins, page numbers bottom left.",
          "- APA citations for all sources, images, media and generative AI use, plus a separate References page; no links evaluators must open.",
          "- PDF of 5 MB or less, through SurveyMonkey Apply, by Fri 4 Dec, 5:00 pm ET.",
          "- Page budget (rendered template, 2 Dec): Table 1 takes about 1.3 pages and the seven figures about 3.5, so the exhibits use about "
          "4.8 of the 11 pages after the title page; that leaves about 6 double-spaced pages (roughly 1,650 words) for the team's text. "
          "Cut figures before cutting required content (Figure 2 risk shares and the frontier are the most optional).",
          "- The template PDF is about 0.8 MB, well under the 5 MB limit.", "",
          "# Pat's decisions (student judgments)", "",
          "- Made (4 Dec): the headline history excludes the Great Depression (1940-2025: 100.00% funded); the co-sponsor range is given by "
          "2031 market case (weak, typical, strong) with a minimum at 95% confidence, the median and an upper end; the stock part of the 2028 "
          "contribution is planned for the graded finalists, in the text, not in Table 1; OTC ADRs are allowed.",
          "- Made (4 Dec, later): the stock part of the 2028 contribution goes to the 5 names that pass both rules and the management "
          "grade (ACGL, CI, LDOS, TMUS, VICI).",
          "- Still open: the hold-back (0%, 10%, 20% or another level; 3.2 shows what each covers); whether a grader changes a guidance "
          "grade now that the company guidance is found (3.10).",
          "- Which stock to walk through in depth: Wolters Kluwer (prepared; M12 rank 12 of 19) or Deckers (passes every test; 2.10).", ""]
    (OUT / "fact_pack.md").write_text("\n".join(L) + "\n")
    # every number the report draft uses (tools/build_report_draft.js reads this, so the draft and the fact pack agree)
    sim = [[c.strip() for c in l.strip().strip("|").split("|")] for l in hs.splitlines()
           if l.startswith(("| S&P 500 index", "| Our 2027", "| With the 2028", "| For comparison"))]
    sleeves_fit = [[c.strip() for c in l.strip().strip("|").split("|")] for l in hs.splitlines()
                   if l.startswith(("| A: our", "| Finalists,", "| B: two", "| B7:", "| B8:", "| B5:"))]
    key = dict(sleeves=S["sleeves"], counts=S["counts"], hhi=S["hhi"], n_eff=S["n_eff"], region=S["region"], sector=S["sector"],
               equity=S["equity"], nvda=S["nvda"], taiwan=S["taiwan"], ai=S["ai"], risk={k: list(v) for k, v in rs.items()}, vol=vol,
               funded_1940=st[(1940, "share_1.00")]["funded"], funded_1928=st[(1928, "share_1.00")]["funded"],
               q1928=st[(1928, "share_1.00")]["q"], holdback={hb: st[(1940, sh)]["q"] for sh, hb in
                                                            (("share_1.00", "0%"), ("share_0.90", "10%"), ("share_0.80", "20%"))},
               cond=cond, reserve=reserve, fan=m07_fan(1940), reserve_at={f"{y:.4f}": reserve_at(y) for y in (RATE, 0.045, 0.04, 0.035, 0.03)},
               replays=replays, sim=sim, sim_sleeves=sleeves_fit, split=sp, tests=tests, amt=S["amt"],
               grades={r["ticker"]: [int(r[k]) for k in ("capital_allocation", "guidance_record", "governance", "controversies")]
                       for r in csv.DictReader(open(ROOT / "inputs/screen/management_grades.csv")) if r["capital_allocation"]},
               all_treasury_left=300000 * (1 + RATE) ** 6 + 150000 * (1 + RATE) ** 5 - reserve,
               mean_left=exact(1940)["mean"], n_paths=exact(1940)["n"], n_paths_1928=exact(1928)["n"], p50k=p50k, bal50k=bal50k,
               bal50k_share=bal50k_share, bonds_share=bonds,
               volmodels={k: dict(results=v["results"], gjr=v["gjr"], hmm=v["hmm"]) for k, v in vm.items() if k in ("1940", "1928")},
               volholdings=vm["holdings"],
               cover=dict(bonds_p50=hc["bonds_p50"], buy_p50=hc["buy_p50"],
                          yields={f"{y:.4f}": dict(factor=v["factor"], extra_p50=v["extra_p50"], short=v["short"],
                                                   cover={f"{h:.2f}": c for h, c in v["cover"].items()}) for y, v in hc["yields"].items()}),
               sens=[[c.strip() for c in l.strip().strip("|").split("|")] for l in hs.splitlines() if l.startswith("| Plus Everest")],
               stocks=[(t, COUNTRY[STOCK[t][0]], cg[STOCK[t][0]]["grade"], sc[STOCK[t][2]]["alpha"], sc[STOCK[t][2]]["beta"],
                        sc[STOCK[t][2]]["etf"], sc[STOCK[t][2]]["etf_alpha"], sc[STOCK[t][2]]["etf_beta"]) for t in STOCK])
    (OUT / "key_numbers.json").write_text(json.dumps(key, indent=1, default=float))
    print(f"wrote {OUT / 'fact_pack.md'} and {len(figs)} figures")


if __name__ == "__main__":
    main()
