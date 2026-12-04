"""Exact distribution of M07's block bootstrap (4 Dec 2026, TEST): python -m m07.exact -> outputs/m07/M07_exact_summary.md

Why: with 5-year blocks, a six-year path (2027-2032) is one whole block plus the first year of a second block, so the
bootstrap has only n x n equally likely paths (n = years of history: 7,396 for 1940-2025, 9,604 for 1928-2025). M07's
Monte Carlo (m07.sim) draws 10,000 of them at random, which leaves sampling error in the percentiles: about +/- $1,500
on the 10th percentile of the 2033 leftover, and a wrong step for the 5th percentile seen from 2031, where only n
two-year outcomes exist. This module evaluates every path once with M07's own functions, so the results have no
sampling error. The model, inputs and student judgments are unchanged (m07.sim docstring).

"At least X with confidence c" is the largest outcome X for which at least a share c of the paths give X or more.
"""
import math
from pathlib import Path

from m07 import sim as ms

OUT = Path(__file__).resolve().parents[1] / "outputs" / "m07"


def paths(start, case="BASE"):
    """Every equally likely six-year path: block start a (five years), then the first year of block start b."""
    s = ms.shifted(ms.history(start), ms.ARITH[case])
    n = len(s)
    return [[s[(a + k) % n] for k in range(5)] + [s[b]] for a in range(n) for b in range(n)]


def paths_2y(start, case="BASE"):
    """Every equally likely two-year path (2031-2032) inside one block."""
    s = ms.shifted(ms.history(start), ms.ARITH[case])
    return [[s[a], s[(a + 1) % len(s)]] for a in range(len(s))]


def at_least(xs, conf):
    xs = sorted(xs)
    return xs[int(math.floor((1 - conf) * len(xs) + 1e-9))]


def share_at_least(xs, x):
    """Share of the paths that give x or more."""
    return sum(1 for v in xs if v >= x) / len(xs)


def balance_for_minimum(start, target, conf, case="BASE"):
    """Smallest 2031 balance whose 'at least' value at confidence conf reaches target (bisection, to the dollar)."""
    lo, hi = ms.floor(2031, ms.BOND_YIELD, ms.MARGIN), 2_000_000.0
    while hi - lo > 0.5:
        mid = (lo + hi) / 2
        if at_least(from_2031(start, mid, case)["left"], conf) >= target:
            hi = mid
        else:
            lo = mid
    return hi


def from_2027(start, case="BASE"):
    rows = ms.simulate(paths(start, case))
    left = [r["leftover"] for r in rows]
    fan = []
    for k, year in enumerate(range(ms.FIRST_YEAR, 2034)):
        w = [r["wealth"][k] for r in rows]
        fan.append(dict(year=year, floor=ms.floor(year, ms.BOND_YIELD, ms.MARGIN), **{f"p{p}": ms.q(w, p / 100) for p in (10, 25, 50, 75, 90)}))
    return dict(n=len(rows), funded=sum(r["success"] for r in rows) / len(rows), left=left, fan=fan,
                w31=[r["value_2031"] for r in rows], mean=sum(left) / len(left), zero=sum(1 for x in left if x <= 0.005) / len(left))


def from_2031(start, balance, case="BASE"):
    left, ok = [], 0
    for rets in paths_2y(start, case):
        w, _ = ms.run_path(rets, start_year=2031, start_wealth=balance, contributions={})
        rv, paid = ms.year_2033(w[-1])
        left.append(max(0.0, w[-1] - rv["reserve_required"]))
        ok += paid["all_payments_funded"]
    return dict(n=len(left), funded=ok / len(left), left=left)


def quantiles(left, share=1.0):
    g = [share * x for x in left]
    return {5: at_least(g, 0.95), 10: at_least(g, 0.90), 25: ms.q(g, 0.25), 50: ms.q(g, 0.50), 75: ms.q(g, 0.75), 90: ms.q(g, 0.90),
            95: ms.q(g, 0.95)}


def reserve_cost(y):
    """Cost at the start of 2033 of the ten $50,000 payments (the first paid at once) at yield y."""
    return sum(50_000 / (1 + y) ** k for k in range(10))


def holdback_cover(start=1940, yields=(0.045, 0.04, 0.035, 0.03), holdbacks=(0.05, 0.10, 0.20), case="BASE"):
    """What a hold-back covers if yields in January 2033 are below the 5.24% the model assumes (TEST).

    Under the floor rule the plan holds bonds = floor - cushion, so part of the reserve is still in stocks at the end of
    2032 and is bought in January 2033 at that day's yields. ASSUMPTION: the part bought then costs more in the same
    proportion as the whole reserve would (reserve_cost(y) / reserve_cost(5.24%) - 1). A path is 'covered' when the
    hold-back (a share of the leftover) is at least that extra cost; 'short' when the extra cost exceeds the whole
    leftover, so the reserve itself could not be completed."""
    base = reserve_cost(ms.BOND_YIELD)
    rows = []
    for rets in paths(start, case):
        w, share = ms.run_path(rets)
        bonds = (w[5] - share[5] * w[5]) * (1 + ms.BOND_YIELD)       # Treasuries held when 2033 starts
        rows.append((max(0.0, w[6] - base), max(0.0, min(base, w[6]) - bonds)))
    n = len(rows)
    out = dict(reserve=base, bonds_p50=base - ms.q([b for _, b in rows], 0.5), buy_p50=ms.q([b for _, b in rows], 0.5), yields={})
    for y in yields:
        f = reserve_cost(y) / base - 1
        out["yields"][y] = dict(factor=f, whole=base * f, extra_p50=ms.q([b * f for _, b in rows], 0.5),
                                cover={h: sum(1 for l, b in rows if h * l >= b * f) / n for h in holdbacks},
                                short=sum(1 for l, b in rows if b * f > l) / n)
    return out


def money(x):
    return f"${x:,.0f}"


def main():
    L = ["# M07 exact: every path of the block bootstrap (TEST, 4 Dec 2026)", "",
         "Generated by `python -m m07.exact`; reasons and definitions in the module docstring. Same model as M07 (floor rule m = 2, "
         "5.24% ladder yield, BASE mean 6.95%, 5-year blocks); only the sampling is replaced by a full enumeration. "
         "**Simulation results do not prove future outcomes.**", "",
         "| History | Paths | All payments funded | 2033 leftover: at least (95%) | At least (90%) | Median | 90th percentile | Mean |",
         "|---|---|---|---|---|---|---|---|"]
    for start, lab in ((1940, "1940-2025 (headline)"), (1928, "1928-2025 (with the Great Depression)")):
        d = from_2027(start)
        q = quantiles(d["left"])
        L.append(f"| {lab} | {d['n']:,} | {d['funded']:.2%} | {money(q[5])} | {money(q[10])} | {money(q[50])} | {money(q[90])} | {money(d['mean'])} |")
    L += ["", "M07's 10,000-path sample for comparison: 1940-2025 100.00%, $27,772, $48,498, $199,626, $404,798; 1928-2025 95.32%, "
          "$8,566, $29,584, $201,260, $452,521.", "",
          "## Seen from a known 2031 balance (1940-2025; 86 equally likely two-year outcomes)", "",
          "| 2031 state | Balance | Funded | At least (95%) | At least (90%) | Median | 90th percentile |", "|---|---|---|---|---|---|---|"]
    d = from_2027(1940)
    for lab, p in (("Weak markets (10th percentile balance)", 0.10), ("Typical (median)", 0.50), ("Strong (90th percentile)", 0.90)):
        bal = ms.q(d["w31"], p)
        c = from_2031(1940, bal)
        q = quantiles(c["left"])
        L.append(f"| {lab} | {money(bal)} | {c['funded']:.2%} | {money(q[5])} | {money(q[10])} | {money(q[50])} | {money(q[90])} |")
    need = balance_for_minimum(1940, 50_000, 0.95)
    L += ["", f"A $50,000 minimum (Pat, 4 Dec): seen from today, {share_at_least(d['left'], 50_000):.2%} of the paths leave $50,000 or more "
          f"(the 95% minimum is {money(at_least(d['left'], 0.95))}). Seen from 2031, $50,000 is the 95% minimum once the balance is at least "
          f"{money(need)}, which {share_at_least(d['w31'], need):.2%} of the paths reach."]
    hc = holdback_cover()
    L += ["", "## What a hold-back covers if 2033 yields are below 5.24% (1940-2025; method in `holdback_cover`)", "",
          f"On a median path {money(hc['bonds_p50'])} of the {money(hc['reserve'])} reserve is already in Treasuries when 2033 starts and "
          f"{money(hc['buy_p50'])} is bought in January 2033.", "",
          "| Yield in January 2033 | Extra cost of the part bought then | Median extra cost | If the whole reserve were bought then | "
          + " | ".join(f"Covered by a {h:.0%} hold-back" for h in (0.05, 0.10, 0.20)) + " | Reserve itself short |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {y:.2%} | +{v['factor']:.2%} | {money(v['extra_p50'])} | {money(v['whole'])} | "
          + " | ".join(f"{v['cover'][h]:.1%} of paths" for h in (0.05, 0.10, 0.20)) + f" | {v['short']:.2%} of paths |" for y, v in hc["yields"].items()]
    L += ["", "The sampled 95% minimums in M07_summary.md ($16,028, $42,354, $82,809) sat one step too low: with 86 outcomes the four worst "
          "are 4.65% of the paths, so the fifth worst is the 95% minimum."]
    (OUT / "M07_exact_summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
