"""M07 with our actual holdings (4 Dec 2026, TEST): python -m m07.holdings  -> outputs/m07/M07_holdings_summary.md

Pat 4 Dec: simulate Laura's plan with the stocks we actually hold, first as held in 2027, then with the 2028 additions.
Market paths: every one of the 7,396 equally likely six-year paths of M07's block bootstrap (m07.exact: S&P 500 years
1940-2025, Great Depression excluded; 5-year blocks; mean set to M02 BASE 6.95%), each used REPS = 4 times with a new
draw of the sleeves' own shocks (29,584 scenarios). Same floor, reserve and payment logic as M07 (m07.sim). The index
rows have no shocks, so they are exact and equal to m07.exact.

How the holdings are modelled (single-index model; student judgments, Pat to confirm):
- A sleeve's yearly return = T-bill + beta x (market - T-bill) + its own shock. Beta and the shock's size come from
  60 monthly USD returns against SPY (Nov 2021-Oct 2026, Yahoo, RESEARCH). The shock is normal with that annualized
  residual volatility, independent year to year (seed 20261204); the same shocks are used in every run.
- No alpha is assumed (zero): past alpha does not predict returns. T-bill 4.00% (3-month, 30 Oct 2026, RESEARCH), so a
  sleeve's expected return = 4.00% + beta x (6.95% - 4.00%).
- Sleeve A, the 2027 portfolio: the risky part of Table 1 at its $300,000 weights (VOO, VXUS, XLI, XLK, XLV, XLF and
  the ten stocks; the stocks as m04.frontier's composite at 6 Nov weights).
- Sleeves B, with the 2028 additions: from 2028, two thirds sleeve A and one third the added names equally weighted
  (ASSUMPTION until sizes are set; on a median path the new stock money under m = 2 is about a third of the sleeve).
  Variants: all 12 finalists, the 7 passing both rules, the 8 new names passing the team's management grade (Deckers
  is already held at its loss-budget maximum), and the 5 of those that also pass the alpha rule.
- 2027: Laura's $300,000 held like Table 1 (66.2% in sleeve A; the ladder and cash, 33.8%, at the 5.24% ladder yield).
  From 2028: the IPS floor rule, stocks = 2 x cushion (at most 100%), rebalanced yearly.
Simulation results do not prove future outcomes.
"""
import random
from pathlib import Path

import numpy as np

from m04 import frontier as fr
from m07 import exact as mx
from m07 import sim as ms

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "m07"
TBILL = 0.04
SEED_SHOCKS = 20261204
FIN_SHARE = 1 / 3
REPS = 4   # draws of the sleeves' own shocks per market path
FINALISTS = ["ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI", "CMCSA", "EXE", "FISV", "LULU", "O"]
BOTH = {"ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI"}  # pass our rule and the winner's
# Team management grades (4 Dec 2026; inputs/screen/management_grades.csv): average of capital allocation, guidance record,
# governance, controversies; pass = 3.0 or more (student judgment, Pat 17 Nov)
GRADES = {"ACGL": 4.00, "CI": 3.50, "DECK": 3.50, "EG": 2.50, "LDOS": 3.25, "TMUS": 3.50, "VICI": 4.25,
          "CMCSA": 2.75, "EXE": 3.75, "FISV": 2.50, "LULU": 3.25, "O": 4.75}
PASS = 3.0
GRADED = [t for t in FINALISTS if GRADES[t] >= PASS]
# Deckers is already held at its 2% loss-budget maximum, so the new 2028 stock money goes to the other graded names
NEW = [t for t in GRADED if t != "DECK"]
NEW_BOTH = [t for t in NEW if t in BOTH]
WORST = {"LULU": 0.833, "CI": 0.686, "ACGL": 0.420, "TMUS": 0.313, "LDOS": 0.225, "O": 0.116}  # worst calendar-year loss (docs/finalists_2026-11-19.md)
SIZED = {}


def table1():
    amt = {}
    for line in (ROOT / "outputs/portfolio/final_report_holdings_table.md").read_text().splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 5 and c[3].startswith("$"):
            amt[c[0]] = (c[2], float(c[3].strip("$").replace(",", "")))
    return amt


def capped_sizes(total, caps):
    """Equal positions, each held at or below its cap (None = no cap); money above a cap is shared among the others."""
    size, free, left = {}, list(caps), total
    while free:
        each = left / len(free)
        over = [t for t in free if caps[t] is not None and caps[t] < each]
        if not over:
            size.update({t: each for t in free})
            break
        for t in over:
            size[t] = caps[t]
            left -= caps[t]
            free.remove(t)
    return size


def sleeves(finalists=None, weights=None, start="2021-10"):
    """Monthly returns of sleeves A, F (finalists; equal weights unless given) and B, the market (SPY), and the 2027 risky share."""
    finalists = finalists or FINALISTS
    R = fr.returns(start)  # 60 months by default, columns fr.ASSETS
    months = sorted(m for m in fr.series("SPY") if m >= start)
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
        live = [(px[t][b] / px[t][a] - 1, weights[t] if weights else 1.0) for t in finalists if a in px[t] and b in px[t]]
        F.append(sum(r * w for r, w in live) / sum(w for _, w in live))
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
    q = {p: ms.q(left, p / 100) for p in (25, 50, 75, 90)}
    q[5], q[10] = mx.at_least(left, 0.95), mx.at_least(left, 0.90)   # 'at least X in 95% / 90% of the scenarios'
    return dict(funded=funded / n, below=below / n, q=q, worst5=sum(sorted(left)[: n // 20]) / (n // 20))


def money(x):
    return f"${x:,.0f}"


def split_2028(market_paths, shocks, A, risky27):
    """How the $150,000 divides at the start of 2028 under stocks = 2 x cushion (Table 1 mix held through 2027)."""
    new_stock, wealth = [], []
    for m, z in zip(market_paths, shocks):
        rc = TBILL + A[0] * (m[0] - TBILL) + A[1] * z[0]
        risky = risky27 * 300_000 * (1 + rc)
        w = risky + (1 - risky27) * 300_000 * (1 + ms.BOND_YIELD) + 150_000
        new_stock.append(ms.stocks(w, ms.floor(2028, ms.BOND_YIELD, ms.MARGIN), ms.M, ms.CAP) - risky)
        wealth.append(w)
    return dict(stock={p: ms.q(new_stock, p / 100) for p in (10, 50, 90)}, wealth=ms.q(wealth, 0.5),
                over=sum(1 for x in new_stock if x > 150_000) / len(new_stock))


def main():
    monthly, mkt, risky27 = sleeves()
    fits = {k: fit(v, mkt) for k, v in monthly.items()}
    both, _, _ = sleeves([t for t in FINALISTS if t in BOTH])  # Pat 4 Dec: the winner's alpha rule added for the 2028 names
    fits["B7"] = fit(both["B"], mkt)
    fits["B8"] = fit(sleeves(NEW)[0]["B"], mkt)
    fits["B5"] = fit(sleeves(NEW_BOTH)[0]["B"], mkt)
    market_paths = mx.paths(1940) * REPS
    rng = random.Random(SEED_SHOCKS)
    shocks = [[rng.gauss(0, 1) for _ in ms.YEARS] for _ in market_paths]
    pair = lambda k: (fits[k]["beta"], fits[k]["sigma"])
    A, SP = pair("A"), (1.0, 0.0)
    runs = [
        ("S&P 500 index as the stock sleeve, floor rule from 2027 (M07 headline)", SP, SP, None),
        ("S&P 500 index, Table 1 mix held in 2027, then the floor rule", SP, SP, risky27),
        ("Our 2027 portfolio held like Table 1 in 2027, then the floor rule (sleeve A throughout)", A, A, risky27),
        ("With the 2028 additions, all 12 finalists (before the management grade)", A, pair("B"), risky27),
        ("With the 2028 additions, the 7 that pass both rules (before the management grade)", A, pair("B7"), risky27),
        (f"With the 2028 additions, the {len(NEW)} new names that pass the management grade", A, pair("B8"), risky27),
        (f"With the 2028 additions, the {len(NEW_BOTH)} of them that also pass the alpha rule", A, pair("B5"), risky27),
        ("For comparison: sleeve A under the floor rule from 2027 (not held like Table 1)", A, A, None),
    ]
    res = [(name, stats([run(m, z, s27, s28, r27) for m, z in zip(market_paths, shocks)])) for name, s27, s28, r27 in runs]
    sp = split_2028(market_paths, shocks, A, risky27)
    # Pat 4 Dec: the stock part of the 2028 contribution goes to the 5 names that pass both rules and the management grade.
    budget = 0.02 * sp["wealth"]
    sizes = capped_sizes(sp["stock"][50], {t: (budget / WORST[t] if t in WORST else None) for t in NEW_BOTH})
    f = fit(sleeves(NEW_BOTH, sizes)[0]["B"], mkt)
    sized = (f, stats([run(m, z, A, (f["beta"], f["sigma"]), risky27) for m, z in zip(market_paths, shocks)]))
    sens = []  # Pat 4 Dec: the company guidance that exists was looked up; these two pass only if their guidance grade became 4
    for lab, names in (("Plus Everest: the 6 that would pass both rules and the grade if Everest's guidance grade became 4", NEW_BOTH + ["EG"]),):
        f = fit(sleeves(names)[0]["B"], mkt)
        sens.append((lab, f, stats([run(m, z, A, (f["beta"], f["sigma"]), risky27) for m, z in zip(market_paths, shocks)])))

    exp = lambda b: TBILL + b * (ms.ARITH["BASE"] - TBILL)
    L = ["# M07 with our actual holdings (TEST, 4 Dec 2026)", "",
         "Generated by `python -m m07.holdings`; method and student judgments in the module docstring. History 1940-2025 "
         "(Great Depression excluded, Pat 4 Dec); every one of the 7,396 equally likely market paths, each with 4 draws of the sleeves' own "
         "shocks (29,584 scenarios; the index rows are exact). **Simulation results do not prove "
         "future outcomes.**", "",
         "## The sleeves (60 monthly USD returns vs SPY, Nov 2021-Oct 2026)", "",
         "| Sleeve | Beta | Own (residual) volatility | Total volatility | Expected return used (no alpha) | Past alpha (not used) |",
         "|---|---|---|---|---|---|",
         f"| S&P 500 (M07 baseline) | 1.00 | 0% | - | {ms.ARITH['BASE']:.2%} | - |"]
    for k, lab in (("A", "A: our 2027 portfolio (risky part of Table 1)"), ("F", "Finalists, 12 equally weighted"),
                   ("B", "B: two thirds A + one third the 12 finalists"), ("B7", "B7: two thirds A + one third the 7 that pass both rules"),
                   ("B8", f"B8: two thirds A + one third the {len(NEW)} new graded names ({', '.join(NEW)})"),
                   ("B5", f"B5: two thirds A + one third the {len(NEW_BOTH)} that also pass the alpha rule ({', '.join(NEW_BOTH)})")):
        f = fits[k]
        L.append(f"| {lab} | {f['beta']:.2f} | {f['sigma']:.1%} | {f['vol']:.1%} | {exp(f['beta']):.2%} | {f['alpha']:+.1%} |")
    L += ["", f"Table 1 has {risky27:.1%} of the $300,000 in the risky sleeve (core ETFs, tilts and stocks) and the rest in the ladder and cash.", "",
          "## Results", "",
          "| Run | All payments funded | Wealth below the floor at some year start | 2033 leftover: at least (95%) | At least (90%) | Median | 90th percentile | Worst 5% average |",
          "|---|---|---|---|---|---|---|---|"]
    for name, s in res:
        q = s["q"]
        L.append(f"| {name} | {s['funded']:.2%} | {s['below']:.2%} | {money(q[5])} | {money(q[10])} | {money(q[50])} | {money(q[90])} | {money(s['worst5'])} |")
    L += ["", "Leftover = wealth at the start of 2033 less the $401,623 reserve (which pays all ten $50,000 payments, the first included); no hold-back.",
          "", "## The $150,000 at the start of 2028 under stocks = 2 x cushion (sleeve A, Table 1 mix held through 2027)", "",
          "| Path | New money to stocks | To the Treasury ladder |", "|---|---|---|"]
    L += [f"| {lab} | {money(sp['stock'][p])} | {money(150_000 - sp['stock'][p])} |" for p, lab in ((10, "Weak 2027 (10th percentile)"), (50, "Median"), (90, "Strong 2027 (90th percentile)"))]
    L += ["", f"More than the whole $150,000 would go to stocks in {sp['over']:.1%} of paths. Median plan value at the start of 2028: {money(sp['wealth'])}, so the 2% "
          f"worst-year loss budget is {money(budget)} at the plan's scale ({budget / 6000:.2f} x the $6,000 used for WInS). Equal positions in the {len(NEW)} new names "
          f"= {money(sp['stock'][50] / len(NEW))} each on a median path ({money(sp['stock'][50] / len(NEW_BOTH))} with {len(NEW_BOTH)}); loss-budget maximums at that scale: "
          + ", ".join(f"{t} {money(budget / l)}" for t, l in WORST.items())
          + ". Deckers is already held at its maximum ($8,473 held, $8,471 allowed in WInS), so it takes no new money.",
          "", f"## The plan for the stock part of the 2028 contribution (Pat, 4 Dec): the {len(NEW_BOTH)} names that pass both rules and the management grade", "",
          "Sizes on a median path: equal positions, each held at or below its 2% loss-budget maximum (money above a maximum is shared among the others).", "",
          "| Company | Size | Loss-budget maximum | Share of the plan's value |", "|---|---|---|---|"]
    L += [f"| {t} | {money(sizes[t])} | {money(budget / WORST[t]) if t in WORST else 'none (no large losing year)'} | {sizes[t] / sp['wealth']:.1%} |" for t in NEW_BOTH]
    L += ["", f"With these sizes instead of equal weights: beta {sized[0]['beta']:.2f}, own volatility {sized[0]['sigma']:.1%}; all payments funded "
          f"{sized[1]['funded']:.2%}; 2033 leftover at least {money(sized[1]['q'][5])} (95%) or {money(sized[1]['q'][10])} (90%), median {money(sized[1]['q'][50])}. "
          "The equal-weight row in the results table is the reported figure; this is the check that sizing does not change it.",
          "", "## Sensitivity: the guidance grades (not the plan; the grades are the team's)", "",
          "Comcast would also pass the grade with a guidance grade of 4, but it does not pass the alpha rule, so it would not be bought either way.", "",
          "| Set of new names for the 2028 stock money | Beta | All payments funded | At least (95%) | At least (90%) | Median |", "|---|---|---|---|---|---|"]
    L += [f"| {lab} | {f['beta']:.2f} | {s['funded']:.2%} | {money(s['q'][5])} | {money(s['q'][10])} | {money(s['q'][50])} |" for lab, f, s in sens]
    L += ["", "## Reading the runs", "",
          "- Row 1 is the exact headline result (m07.exact; M07's 10,000-path sample gave a median of $199,626 and a 90% minimum of $48,498).",
          "- Row 2 vs row 1, and the last row vs row 3: holding Table 1's mix in 2027 instead of following the floor rule from the first day changes almost nothing.",
          "- Rows 6-7 vs row 3: the effect of adding the graded finalists with the stock part of the 2028 contribution.",
          f"- All 12 finalists: {', '.join(FINALISTS)}. Pass both strategies: {', '.join(t for t in FINALISTS if t in BOTH)}. "
          f"Fail the management grade (below {PASS}): {', '.join(t for t in FINALISTS if GRADES[t] < PASS)}.",
          "- Limits: equal weights among the new names (ASSUMPTION; real sizes are capped by the loss budget); one index explains the market part "
          "of every sleeve; the own shocks are normal and independent each year (real crashes hit sectors together); betas are from five years "
          "that include the 2022 fall and the AI rally."]
    (OUT / "M07_holdings_summary.md").write_text("\n".join(L) + "\n")
    import json
    SIZED.update(sizes=sizes, beta=sized[0]["beta"], funded=sized[1]["funded"], q5=sized[1]["q"][5], q10=sized[1]["q"][10], q50=sized[1]["q"][50])
    (OUT / "M07_holdings_2028_split.json").write_text(json.dumps(dict(
        stock_p10=sp["stock"][10], stock_p50=sp["stock"][50], stock_p90=sp["stock"][90], wealth_2028_median=sp["wealth"], over_150k=sp["over"],
        budget_2pct=budget, new=NEW, new_both=NEW_BOTH, each_new=sp["stock"][50] / len(NEW), each_both=sp["stock"][50] / len(NEW_BOTH),
        cap={t: budget / l for t, l in WORST.items()}, sized=SIZED), indent=1))
    print("\n".join(L))


if __name__ == "__main__":
    main()
