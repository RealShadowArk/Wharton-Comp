"""M07 with our actual holdings (4 Dec 2026, TEST): python -m m07.holdings  -> outputs/m07/M07_holdings_summary.md

Pat 4 Dec: simulate Laura's plan with the stocks we actually hold, first as held in 2027, then with the 2028 additions.
Same market paths as M07's headline (S&P 500 years 1940-2025, Great Depression excluded; 5-year blocks; mean set to
M02 BASE 6.95%; 10,000 paths, seed 20260926) and the same floor, reserve and payment logic (m07.sim).

How the holdings are modelled (single-index model; student judgments, Pat to confirm):
- A sleeve's yearly return = T-bill + beta x (market - T-bill) + its own shock. Beta and the shock's size come from
  60 monthly USD returns against SPY (Nov 2021-Oct 2026, Yahoo, RESEARCH). The shock is normal with that annualized
  residual volatility, independent year to year (seed 20261204); the same shocks are used in every run.
- No alpha is assumed (zero): past alpha does not predict returns. T-bill 4.00% (3-month, 30 Oct 2026, RESEARCH), so a
  sleeve's expected return = 4.00% + beta x (6.95% - 4.00%).
- Sleeve A, the 2027 portfolio: the risky part of Table 1 at its $300,000 weights (VOO, VXUS, XLI, XLK, XLV, XLF and
  the ten stocks; the stocks as m04.frontier's composite at 6 Nov weights).
- Sleeve B, with the 2028 additions: from 2028, two thirds sleeve A and one third the 12 finalists equally weighted
  (the $150,000 is a third of Laura's $450,000; ASSUMPTION until the sizes are set).
- 2027: Laura's $300,000 held like Table 1 (66.2% in sleeve A; the ladder and cash, 33.8%, at the 5.24% ladder yield).
  From 2028: the IPS floor rule, stocks = 2 x cushion (at most 100%), rebalanced yearly.
Simulation results do not prove future outcomes.
"""
import random
from pathlib import Path

import numpy as np

from m04 import frontier as fr
from m07 import sim as ms

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "m07"
TBILL = 0.04
SEED_SHOCKS = 20261204
FIN_SHARE = 1 / 3
FINALISTS = ["ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI", "CMCSA", "EXE", "FISV", "LULU", "O"]
BOTH = {"ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI"}  # pass our rule and the winner's
# Team management grades (4 Dec 2026; inputs/screen/management_grades.csv): average of capital allocation, guidance record,
# governance, controversies; pass = 3.0 or more (student judgment, Pat 17 Nov)
GRADES = {"ACGL": 4.00, "CI": 3.50, "DECK": 3.50, "EG": 2.50, "LDOS": 3.25, "TMUS": 3.50, "VICI": 4.25,
          "CMCSA": 2.75, "EXE": 3.75, "FISV": 2.50, "LULU": 3.25, "O": 4.75}
PASS = 3.0
GRADED = [t for t in FINALISTS if GRADES[t] >= PASS]


def table1():
    amt = {}
    for line in (ROOT / "outputs/portfolio/final_report_holdings_table.md").read_text().splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 5 and c[3].startswith("$"):
            amt[c[0]] = (c[2], float(c[3].strip("$").replace(",", "")))
    return amt


def sleeves(finalists=None):
    """Monthly returns of sleeves A, F (finalists) and B, the market (SPY), and the 2027 risky share."""
    finalists = finalists or FINALISTS
    R = fr.returns("2021-10")  # 60 months, columns fr.ASSETS
    months = sorted(m for m in fr.series("SPY") if m >= "2021-10")
    spy = fr.series("SPY")
    mkt = np.array([spy[b] / spy[a] - 1 for a, b in zip(months, months[1:])])
    amt = table1()
    stocks = sum(v for t, v in amt.values() if t.startswith("Stock"))
    w = np.array([amt[k][1] for k in ("VOO", "VXUS", "XLI", "XLK", "XLV", "XLF")] + [stocks])
    risky27 = w.sum() / 300_000
    A = R[:, :7] @ (w / w.sum())
    px = {t: fr.series(t) for t in finalists}
    F = []
    for a, b in zip(months, months[1:]):
        live = [px[t][b] / px[t][a] - 1 for t in finalists if a in px[t] and b in px[t]]
        F.append(sum(live) / len(live))
    F = np.array(F)
    B = (1 - FIN_SHARE) * A + FIN_SHARE * F
    return dict(A=A, F=F, B=B), mkt, risky27


def fit(x, m):
    beta = np.cov(x, m)[0, 1] / np.var(m, ddof=1)
    alpha = x.mean() - beta * m.mean()
    resid = x - alpha - beta * m
    return dict(beta=float(beta), sigma=float(resid.std(ddof=2) * 12 ** 0.5), vol=float(x.std(ddof=1) * 12 ** 0.5),
                alpha=float(alpha * 12))


def run(market, z, s27, s28, risky27):
    """Wealth at the start of 2033, and whether wealth fell below the floor at any year start 2028-2033."""
    w, below = 300_000.0, False
    for k, year in enumerate(ms.YEARS):
        beta, sig = s27 if year == 2027 else s28
        rc = TBILL + beta * (market[k] - TBILL) + sig * z[k]
        s = risky27 * w if (year == 2027 and risky27 is not None) else ms.stocks(w, ms.floor(year, ms.BOND_YIELD, ms.MARGIN), ms.M, ms.CAP)
        w = s * (1 + rc) + (w - s) * (1 + ms.BOND_YIELD) + ms.CONTRIBUTIONS.get(year + 1, 0)
        below |= w < ms.floor(year + 1, ms.BOND_YIELD, ms.MARGIN)
    return w, below


def stats(results):
    left, funded, below, w2028 = [], 0, 0, None
    for w33, b in results:
        rv, paid = ms.year_2033(w33)
        left.append(max(0.0, w33 - rv["reserve_required"]))
        funded += paid["all_payments_funded"]
        below += b
    n = len(results)
    q = {p: ms.q(left, p / 100) for p in (5, 10, 25, 50, 75, 90)}
    return dict(funded=funded / n, below=below / n, q=q, worst5=sum(sorted(left)[: n // 20]) / (n // 20))


def money(x):
    return f"${x:,.0f}"


def main():
    monthly, mkt, risky27 = sleeves()
    fits = {k: fit(v, mkt) for k, v in monthly.items()}
    both, _, _ = sleeves([t for t in FINALISTS if t in BOTH])  # Pat 4 Dec: the winner's alpha rule added for the 2028 names
    fits["B7"] = fit(both["B"], mkt)
    g9, _, _ = sleeves(GRADED)
    fits["B9"] = fit(g9["B"], mkt)
    g6, _, _ = sleeves([t for t in GRADED if t in BOTH])
    fits["B6"] = fit(g6["B"], mkt)
    market_paths = ms.block_paths(ms.shifted(ms.history(1940), ms.ARITH["BASE"]), ms.N_PATHS, len(ms.YEARS), 5, ms.SEED)
    rng = random.Random(SEED_SHOCKS)
    shocks = [[rng.gauss(0, 1) for _ in ms.YEARS] for _ in market_paths]
    A, B, SP = (fits["A"]["beta"], fits["A"]["sigma"]), (fits["B"]["beta"], fits["B"]["sigma"]), (1.0, 0.0)
    B7 = (fits["B7"]["beta"], fits["B7"]["sigma"])
    B9, B6 = (fits["B9"]["beta"], fits["B9"]["sigma"]), (fits["B6"]["beta"], fits["B6"]["sigma"])
    runs = [
        ("M07 baseline: S&P 500 as the stock sleeve, floor rule from 2027", SP, SP, None),
        ("Our 2027 portfolio held like Table 1 in 2027, then the floor rule (sleeve A throughout)", A, A, risky27),
        ("With the 2028 additions: as above, sleeve B (one third finalists) from 2028", A, B, risky27),
        ("With the 2028 additions, only the 7 that pass both rules (beta and alpha)", A, B7, risky27),
        (f"With the 2028 additions, the {len(GRADED)} that pass the management grade", A, B9, risky27),
        (f"With the 2028 additions, the {len([t for t in GRADED if t in BOTH])} that pass both rules and the management grade", A, B6, risky27),
        ("For comparison: sleeve A under the floor rule from 2027 (not held like Table 1)", A, A, None),
    ]
    res = [(name, stats([run(m, z, s27, s28, r27) for m, z in zip(market_paths, shocks)])) for name, s27, s28, r27 in runs]

    exp = lambda b: TBILL + b * (ms.ARITH["BASE"] - TBILL)
    L = ["# M07 with our actual holdings (TEST, 4 Dec 2026)", "",
         "Generated by `python -m m07.holdings`; method and student judgments in the module docstring. History 1940-2025 "
         "(Great Depression excluded, Pat 4 Dec), 10,000 paths, the same market paths as M07. **Simulation results do not prove "
         "future outcomes.**", "",
         "## The sleeves (60 monthly USD returns vs SPY, Nov 2021-Oct 2026)", "",
         "| Sleeve | Beta | Own (residual) volatility | Total volatility | Expected return used (no alpha) | Past alpha (not used) |",
         "|---|---|---|---|---|---|",
         f"| S&P 500 (M07 baseline) | 1.00 | 0% | - | {ms.ARITH['BASE']:.2%} | - |"]
    for k, lab in (("A", "A: our 2027 portfolio (risky part of Table 1)"), ("F", "Finalists, 12 equally weighted"),
                   ("B", "B: two thirds A + one third finalists"), ("B7", "B7: two thirds A + one third the 7 that pass both rules"),
                   ("B9", f"B9: two thirds A + one third the {len(GRADED)} that pass the management grade"),
                   ("B6", "B6: two thirds A + one third those that also pass both rules")):
        f = fits[k]
        L.append(f"| {lab} | {f['beta']:.2f} | {f['sigma']:.1%} | {f['vol']:.1%} | {exp(f['beta']):.2%} | {f['alpha']:+.1%} |")
    L += ["", f"Table 1 has {risky27:.1%} of the $300,000 in the risky sleeve (core ETFs, tilts and stocks) and the rest in the ladder and cash.", "",
          "## Results", "",
          "| Run | All payments funded | Wealth below the floor at some year start | 2033 leftover: at least (95%) | At least (90%) | Median | 90th percentile | Worst 5% average |",
          "|---|---|---|---|---|---|---|---|"]
    for name, s in res:
        q = s["q"]
        L.append(f"| {name} | {s['funded']:.2%} | {s['below']:.2%} | {money(q[5])} | {money(q[10])} | {money(q[50])} | {money(q[90])} | {money(s['worst5'])} |")
    L += ["", "Leftover = wealth at the start of 2033 less the $401,623 reserve (which pays all ten $50,000 payments); no hold-back.",
          "", "## Reading the runs", "",
          "- Row 1 reproduces M07's headline (1940-2025: 100.00% funded, median $199,626).",
          "- Row 2 vs row 4 isolates holding Table 1's mix in 2027 instead of following the floor rule from the first day.",
          "- Row 3 vs row 2 is the effect of adding the finalists with the 2028 contribution.",
          f"- Finalists in sleeve B: {', '.join(FINALISTS)} (equal weights; DECK is also held in WInS). Pass both strategies: "
          f"{', '.join(t for t in FINALISTS if t in BOTH)}; ours only: {', '.join(t for t in FINALISTS if t not in BOTH)}.",
          "- Limits: one index explains the market part of every sleeve; the own shocks are normal and independent each year "
          "(real crashes hit sectors together); betas are from five years that include the 2022 fall and the AI rally."]
    (OUT / "M07_holdings_summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
