"""M07 volatility-model check (TEST, 4 Dec 2026): python -m m07.vol -> outputs/m07/M07_vol_models_summary.md

Why. M07's block bootstrap can only replay years that happened: after the mean shift its worst year is about -42%
(1940-2025), and the floor breaks only below -47.4%. So "no path breaks the floor" partly reflects the sample. Two
standard volatility models generate years that did not happen, with volatility that comes in clusters:

- GJR-GARCH(1,1) with Student-t shocks on monthly log returns (Bollerslev, 1986; Glosten, Jagannathan & Runkle, 1993):
  next month's variance = omega + (alpha + gamma if last month fell) x last shock squared + beta x last variance.
  Large moves follow large moves, falls raise volatility more than rises, and the shocks have fat tails.
- Two-state Markov regime switching (Hamilton, 1989): each month is calm or turbulent, each state has its own mean and
  volatility, and the state persists with a fitted probability. Fitted by the EM (Baum-Welch) algorithm.

Method (student judgments, all TEST):
- Data: month-end closes of the S&P 500 price index (inputs/m07/sp500_monthly_close.csv, Yahoo, RESEARCH; fetched by
  tools/fetch_sp500_monthly.py). Dividends are left out; they do not matter for volatility, and the average is set
  separately (ASSUMPTION). Both of Pat's windows: 1940-2025 (headline) and 1928-2025 (with the Great Depression).
- Each model is fitted by maximum likelihood, then 72 months (2027-2032) are simulated for 200,000 paths, fixed seed.
  A path starts from the model's long-run mix of states (GARCH: 240 burn-in months; regimes: the stationary
  probabilities), because nobody knows which state 2027 starts in.
- The months are compounded into six calendar-year returns. The drift is then set so that the average yearly return
  equals M02 BASE 6.95%, the same target as M07 (every 1 + return is multiplied by one constant, which is the same as
  moving the monthly drift).
- Like-for-like run (the headline of this check): the monthly moves are also scaled by one constant so that the
  volatility of a year equals the bootstrap's (16.9% for 1940-2025). Monthly data scaled up to a year give a lower
  volatility than yearly data (14.8% against 16.9%), so without this the models would look safer for a reason that has
  nothing to do with clustering. Then the three methods share the average and the volatility and differ only in the
  pattern: clustering, fat tails, and years that are not in the sample. The 'as fitted' run is reported next to it.
- The yearly returns go through M07's floor rule unchanged (stocks = 2 x cushion, 5.24% ladder yield, yearly
  rebalancing, Laura's $300,000 in 2027 and $150,000 in 2028).
With our actual portfolio (Pat, 4 Dec; 1940-2025 only, as in m07.holdings):
- The market paths of each model drive the market; our holdings follow them as in Table 2 of the report
  (m07.holdings): sleeve return = T-bill + beta x (market - T-bill) + its own shock, with the beta and own volatility
  measured on 60 months of our holdings, no alpha. Rows: today's holdings, and with the five 2028 names from 2028.
- Second variant: the holdings' own swings grow and shrink with the market's volatility in that year (the own shock
  is multiplied by that year's monthly market volatility over its long-run level; ASSUMPTION), because stock-specific
  risk also rises in turbulent markets.
- Third variant: the holdings' beta and own volatility measured over 15 years (Feb 2011 to Oct 2026, 189 months, the
  longest window all 16 holdings share; today's weights applied backwards, ASSUMPTION) instead of 60 months.
- Direct fit (diagnostic only): the same GJR-GARCH fitted to the monthly returns of today's risky mix itself over
  those 189 months, and to the S&P 500 over the same months. 189 months without a 2008 are too few: the fit for our
  mix stops at the edge of the allowed parameter range, so it is reported as a comparison and never simulated.
- Two guards keep a fat-tailed model from producing absurd months that would distort the average and the volatility:
  a simulated GARCH shock is at most 8 standard deviations (the largest in the data, October 1987, is about 5), and
  simulated volatility is at most twice the highest level the model fits in the data. When the yearly volatility is
  measured for the like-for-like scaling, a simulated gain above +200% in a year counts as +200%.
Limits: parameters are estimates and their uncertainty is not simulated; one index; rebalancing only once a year.
Simulation results do not prove future outcomes.
"""
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy import optimize, special

from m05.reserve import TOLERANCE
from m07 import exact as mx
from m07 import sim as ms

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "inputs" / "m07" / "sp500_monthly_close.csv"
OUT = ROOT / "outputs" / "m07"
SEED = 20261204
N_PATHS = 200_000
MONTHS = 72
BURN = 240
BASE = ms.ARITH["BASE"]
BREACH = (ms.BOND_YIELD - 1) / 2          # one-year stock return below which the floor breaks at m = 2: -47.4%
H_CAP = 4.0                               # simulated volatility is at most twice the highest level fitted in the data (variance x 4)
GAIN_CAP = 2.0                            # volatility is measured with yearly gains above +200% counted as +200% (best real year: +52%)
Z_CAP = 8.0                               # a simulated monthly shock is at most 8 standard deviations (October 1987 was about 5)


def monthly_log_returns(start, end=2025):
    c = {r["month"]: float(r["close"]) for r in csv.DictReader(open(DATA))}
    months = sorted(c)
    return np.array([math.log(c[m] / c[months[i - 1]]) for i, m in enumerate(months) if f"{start}-01" <= m <= f"{end}-12"])


# ---------- GJR-GARCH(1,1) with Student-t shocks ----------
def gjr_variance(x, mu, omega, alpha, gamma, beta):
    e = x - mu
    h = np.empty(len(x))
    h[0] = e.var()
    for t in range(1, len(x)):
        h[t] = omega + (alpha + (gamma if e[t - 1] < 0 else 0.0)) * e[t - 1] ** 2 + beta * h[t - 1]
    return e, h


def gjr_nll(theta, x):
    mu, omega, alpha, gamma, beta, nu = theta
    if alpha + gamma / 2 + beta >= 0.9995:
        return 1e10
    e, h = gjr_variance(x, mu, omega, alpha, gamma, beta)
    ll = (special.gammaln((nu + 1) / 2) - special.gammaln(nu / 2) - 0.5 * math.log(math.pi * (nu - 2))
          - 0.5 * np.log(h) - (nu + 1) / 2 * np.log1p(e ** 2 / (h * (nu - 2))))
    return -float(ll.sum())


def gjr_fit(x):
    v = float(x.var())
    bounds = [(-0.02, 0.03), (v * 1e-4, v), (0.0, 0.5), (0.0, 0.8), (0.0, 0.999), (2.5, 100.0)]
    best = None
    for a, g, b, nu in ((0.05, 0.10, 0.85, 8.0), (0.10, 0.05, 0.80, 6.0), (0.02, 0.20, 0.80, 12.0)):
        start = [float(x.mean()), v * (1 - a - g / 2 - b), a, g, b, nu]
        r = optimize.minimize(gjr_nll, start, args=(x,), method="L-BFGS-B", bounds=bounds)
        if best is None or r.fun < best.fun:
            best = r
    mu, omega, alpha, gamma, beta, nu = (float(t) for t in best.x)
    pers = alpha + gamma / 2 + beta
    h_max = float(gjr_variance(x, mu, omega, alpha, gamma, beta)[1].max())      # highest monthly variance the model sees in the data
    return dict(mu=mu, omega=omega, alpha=alpha, gamma=gamma, beta=beta, nu=nu, persistence=pers, loglik=-float(best.fun), h_max=h_max,
                vol_annual=math.sqrt(12 * omega / (1 - pers)), half_life=math.log(0.5) / math.log(pers))


def gjr_simulate(p, n, rng, months=MONTHS, burn=BURN):
    """Monthly log returns, shape (months, n); every path starts from the long-run variance and is burnt in."""
    h = np.full(n, p["omega"] / (1 - p["persistence"]))
    e = np.zeros(n)
    scale = math.sqrt((p["nu"] - 2) / p["nu"])            # Student-t shocks scaled to variance 1
    out = np.empty((months, n))
    for t in range(burn + months):
        h = p["omega"] + (p["alpha"] + p["gamma"] * (e < 0)) * e ** 2 + p["beta"] * h
        if "h_max" in p:
            h = np.minimum(h, H_CAP * p["h_max"])
        e = np.sqrt(h) * np.clip(rng.standard_t(p["nu"], n) * scale, -Z_CAP, Z_CAP)
        if t >= burn:
            out[t - burn] = p["mu"] + e
    return out


# ---------- two-state Markov regime switching ----------
def hmm_fit(x, iters=2000, tol=1e-10):
    n = len(x)
    mu = np.array([x.mean() + 0.004, x.mean() - 0.015])
    sd = np.array([x.std() * 0.7, x.std() * 1.8])
    P = np.array([[0.97, 0.03], [0.10, 0.90]])
    pi = np.array([0.8, 0.2])
    lls = []
    for _ in range(iters):
        B = np.exp(-0.5 * ((x[:, None] - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi))
        al, c = np.empty((n, 2)), np.empty(n)
        a = pi * B[0]
        c[0] = a.sum()
        al[0] = a / c[0]
        for t in range(1, n):
            a = (al[t - 1] @ P) * B[t]
            c[t] = a.sum()
            al[t] = a / c[t]
        lls.append(float(np.log(c).sum()))
        be = np.ones((n, 2))
        xi = np.zeros((2, 2))
        for t in range(n - 2, -1, -1):
            w = B[t + 1] * be[t + 1] / c[t + 1]
            xi += al[t][:, None] * P * w[None, :]
            be[t] = P @ w
        g = al * be
        if len(lls) > 1 and lls[-1] - lls[-2] < tol:
            break
        P = xi / xi.sum(axis=1, keepdims=True)
        pi = g[0] / g[0].sum()
        mu = (g * x[:, None]).sum(0) / g.sum(0)
        sd = np.sqrt((g * (x[:, None] - mu) ** 2).sum(0) / g.sum(0))
    if sd[0] > sd[1]:                                      # state 0 = calm
        mu, sd, P = mu[::-1], sd[::-1], P[::-1, ::-1]
    stat1 = P[0, 1] / (P[0, 1] + P[1, 0])                  # long-run share of turbulent months
    return dict(mu=mu.tolist(), sd=sd.tolist(), P=P.tolist(), loglik=lls[-1], lls=lls, share_turbulent=float(stat1),
                months_calm=1 / P[0, 1], months_turbulent=1 / P[1, 0])


def hmm_simulate(p, n, rng, months=MONTHS):
    mu, sd, P = np.array(p["mu"]), np.array(p["sd"]), np.array(p["P"])
    s = (rng.random(n) < p["share_turbulent"]).astype(int)
    out = np.empty((months, n))
    for t in range(months):
        out[t] = mu[s] + sd[s] * rng.standard_normal(n)
        s = np.where(rng.random(n) < P[s, s], s, 1 - s)
    return out


# ---------- from months to the plan ----------
def yearly(monthly_log, target=BASE, vol=None):
    """Six calendar-year simple returns per path, shape (6, n), with the average yearly return set to target and,
    if vol is given, the volatility of a year set to vol (the monthly moves are scaled around their mean)."""
    m, k = monthly_log.mean(), 1.0
    for _ in range(20):
        growth = np.exp((m + k * (monthly_log - m)).reshape(-1, 12, monthly_log.shape[1]).sum(axis=1))
        R = growth * ((1 + target) / growth.mean()) - 1
        sd = np.minimum(R, GAIN_CAP).std()          # one absurd simulated year must not set the scale
        if vol is None or abs(sd / vol - 1) < 1e-5:
            break
        k *= vol / sd
    return R


def plan(R):
    """M07's floor rule for every path at once: wealth at the start of 2033, the leftover and whether all payments are funded."""
    w = np.full(R.shape[1], float(ms.CONTRIBUTIONS[ms.FIRST_YEAR]))
    for k, year in enumerate(ms.YEARS):
        s = np.minimum(ms.M * np.maximum(0.0, w - ms.floor(year, ms.BOND_YIELD, ms.MARGIN)), ms.CAP * w)
        w = s * (1 + R[k]) + (w - s) * (1 + ms.BOND_YIELD) + ms.CONTRIBUTIONS.get(year + 1, 0)
    reserve = mx.reserve_cost(ms.BOND_YIELD)
    return w, np.maximum(0.0, w - reserve), w >= reserve - TOLERANCE


def stats(R):
    w, left, ok = plan(R)
    s = np.sort(left)
    n = len(s)
    p = float(ok.mean())
    return dict(funded=p, se=math.sqrt(p * (1 - p) / n), q5=float(s[int(0.05 * n)]), q10=float(s[int(0.10 * n)]),
                q50=float(np.median(s)), q90=float(np.quantile(s, 0.90)), mean=float(s.mean()),
                vol=float(np.minimum(R, GAIN_CAP).std()), year_p1=float(np.quantile(R, 0.01)), year_p01=float(np.quantile(R, 0.001)), year_min=float(R.min()),
                year_max=float(R.max()),
                below_2008=float((R < -0.366).mean()), below_breach=float((R < BREACH).mean()),
                path_breach=float((R < BREACH).any(axis=0).mean()))


SIMS = {}      # the 1940-2025 monthly paths of each model, kept for the holdings runs


def run(start, n=N_PATHS, seed=SEED):
    x = monthly_log_returns(start)
    rng = np.random.default_rng(seed)
    g, h = gjr_fit(x), hmm_fit(x)
    sq = (x - x.mean()) ** 2
    hist = np.array(ms.shifted(ms.history(start), BASE))
    d = mx.from_2027(start)
    boot = dict(funded=d["funded"], se=0.0, q5=mx.at_least(d["left"], 0.95), q10=mx.at_least(d["left"], 0.90), q50=ms.q(d["left"], 0.5),
                q90=ms.q(d["left"], 0.9), mean=d["mean"], vol=float(hist.std()), year_p1=float(hist.min()), year_p01=float(hist.min()),
                year_min=float(hist.min()),
                year_max=float(hist.max()), below_2008=float((hist < -0.366).mean()), below_breach=float((hist < BREACH).mean()),
                path_breach=1 - d["funded"])
    xg, xh = gjr_simulate(g, n, rng), hmm_simulate(h, n, rng)
    if start == 1940:
        SIMS.update({"GJR-GARCH(1,1), Student-t": xg, "Two regimes (calm / turbulent)": xh})
    return dict(start=start, months=len(x), month_vol=float(x.std(ddof=1) * math.sqrt(12)),
                acf_sq=float(np.corrcoef(sq[1:], sq[:-1])[0, 1]), acf_ret=float(np.corrcoef(x[1:], x[:-1])[0, 1]),
                gjr=g, hmm={k: v for k, v in h.items() if k != "lls"},
                results={"Block bootstrap (M07, every path)": boot,
                         "GJR-GARCH(1,1), Student-t": stats(yearly(xg, vol=boot["vol"])),
                         "Two regimes (calm / turbulent)": stats(yearly(xh, vol=boot["vol"]))},
                as_fitted={"GJR-GARCH(1,1), Student-t": stats(yearly(xg)), "Two regimes (calm / turbulent)": stats(yearly(xh))})


# ---------- the same models with our actual portfolio ----------
TBILL = 0.04      # as m07.holdings


def plan_holdings(R, z, s27, s28, risky27, scale=None):
    """m07.holdings.run for every path at once: R = market returns (6, n), z = own shocks (6, n), s = (beta, own volatility).
    In 2027 the risky share is Table 1's (risky27); from 2028 the floor rule. scale (6, n) multiplies the own shocks."""
    w = np.full(R.shape[1], float(ms.CONTRIBUTIONS[ms.FIRST_YEAR]))
    for k, year in enumerate(ms.YEARS):
        beta, sig = s27 if year == ms.FIRST_YEAR else s28
        rc = np.maximum(-1.0, TBILL + beta * (R[k] - TBILL) + sig * z[k] * (1.0 if scale is None else scale[k]))
        if year == ms.FIRST_YEAR and risky27 is not None:
            st = risky27 * w
        else:
            st = np.minimum(ms.M * np.maximum(0.0, w - ms.floor(year, ms.BOND_YIELD, ms.MARGIN)), ms.CAP * w)
        w = st * (1 + rc) + (w - st) * (1 + ms.BOND_YIELD) + ms.CONTRIBUTIONS.get(year + 1, 0)
    return w


def summ(w):
    reserve = mx.reserve_cost(ms.BOND_YIELD)
    left = np.sort(np.maximum(0.0, w - reserve))
    n, p = len(left), float((w >= reserve - TOLERANCE).mean())
    return dict(funded=p, se=math.sqrt(p * (1 - p) / n), q5=float(left[int(0.05 * n)]), q10=float(left[int(0.10 * n)]),
                q50=float(np.median(left)), q90=float(np.quantile(left, 0.90)))


def vol_scale(monthly_log):
    """Each year's monthly volatility over its long-run level, shape (6, n); the squares average 1."""
    rv = monthly_log.reshape(-1, 12, monthly_log.shape[1]).std(axis=1)
    return rv / math.sqrt((rv ** 2).mean())


def holdings(market, n=N_PATHS, seed=SEED + 1):
    """market: {model name: monthly log returns (72, n)} for 1940-2025. Returns the rows for each sleeve and method."""
    import random

    from m07 import holdings as mh
    monthly, mkt, risky27 = mh.sleeves()
    fa, fb = mh.fit(monthly["A"], mkt), mh.fit(mh.sleeves(mh.NEW_BOTH)[0]["B"], mkt)
    A, B5 = (fa["beta"], fa["sigma"]), (fb["beta"], fb["sigma"])
    sleeves = {"S&P 500 index": ((1.0, 0.0), (1.0, 0.0)), "Our holdings today": (A, A),
               f"Plus the {len(mh.NEW_BOTH)} names for 2028": (A, B5)}
    # the bootstrap rows exactly as in m07.holdings (every path, 4 draws of the own shocks, the same seed)
    Rb = np.array(mx.paths(1940) * mh.REPS).T
    r_ = random.Random(mh.SEED_SHOCKS)
    zb = np.array([[r_.gauss(0, 1) for _ in ms.YEARS] for _ in range(Rb.shape[1])]).T
    hist_vol = float(np.array(ms.shifted(ms.history(1940), BASE)).std())
    rng = np.random.default_rng(seed)
    out = {name: {"Block bootstrap (M07, every path)": summ(plan_holdings(Rb, zb, s27, s28, risky27))} for name, (s27, s28) in sleeves.items()}
    scaled = {name: {} for name in sleeves}
    for model, x in market.items():
        R, z, sc = yearly(x, vol=hist_vol), rng.standard_normal((6, x.shape[1])), vol_scale(x)
        for name, (s27, s28) in sleeves.items():
            out[name][model] = summ(plan_holdings(R, z, s27, s28, risky27))
            scaled[name][model] = summ(plan_holdings(R, z, s27, s28, risky27, sc))
    # the same holdings measured over the longest window they share (15 years) instead of 60 months
    m15, k15, _ = mh.sleeves(start="2011-01")
    la, lb = mh.fit(m15["A"], k15), mh.fit(mh.sleeves(mh.NEW_BOTH, start="2011-01")[0]["B"], k15)
    long = {"Our holdings today": ((la["beta"], la["sigma"]),) * 2,
            f"Plus the {len(mh.NEW_BOTH)} names for 2028": ((la["beta"], la["sigma"]), (lb["beta"], lb["sigma"]))}
    rows15 = {name: {"Block bootstrap (M07, every path)": summ(plan_holdings(Rb, zb, s27, s28, risky27))} for name, (s27, s28) in long.items()}
    rng = np.random.default_rng(seed)                       # the same market paths and own shocks as above
    for model, x in market.items():
        R, z = yearly(x, vol=hist_vol), rng.standard_normal((6, x.shape[1]))
        for name, (s27, s28) in long.items():
            rows15[name][model] = summ(plan_holdings(R, z, s27, s28, risky27))
    return dict(rows=out, own_swings_with_market=scaled, measured_15_years=rows15, beta_A=fa["beta"], sigma_A=fa["sigma"],
                beta_B5=fb["beta"], sigma_B5=fb["sigma"], beta_A15=la["beta"], sigma_A15=la["sigma"], beta_B515=lb["beta"],
                sigma_B515=lb["sigma"], months15=len(k15), risky27=risky27)


def direct():
    """GJR-GARCH fitted to today's risky mix itself and to the S&P 500 over the same months (Feb 2011 - Oct 2026)."""
    from m04 import frontier as fr
    from m07 import holdings as mh
    R = fr.returns("2011-01")
    amt = mh.table1()
    w = np.array([amt[k][1] for k in ("VOO", "VXUS", "XLI", "XLK", "XLV", "XLF")] + [sum(v for t, v in amt.values() if t.startswith("Stock"))])
    months = sorted(m for m in fr.series("SPY") if m >= "2011-01")
    spy = fr.series("SPY")
    series = {"Our risky mix (today's weights)": R[:, :7] @ (w / w.sum()),
              "S&P 500 (SPY), same months": np.array([spy[b] / spy[a] - 1 for a, b in zip(months, months[1:])])}
    out = {}
    for name, x in series.items():
        lx = np.log1p(x)
        g = gjr_fit(lx)
        out[name] = dict(months=len(x), vol=float(lx.std(ddof=1) * math.sqrt(12)), worst_month=float(x.min()), fit=g,
                         at_edge=bool(g["gamma"] > 0.79 or g["alpha"] > 0.49 or g["nu"] < 2.6))
    return dict(series=out, first=months[1], last=months[-1])


def money(x):
    return f"${x:,.0f}"


def main():
    runs = {s: run(s) for s in (1940, 1928)}
    L = ["# M07 volatility-model check: GARCH and regime switching (TEST, 4 Dec 2026)", "",
         "Generated by `python -m m07.vol`; method, sources and student judgments in the module docstring. A sensitivity check on the "
         f"block bootstrap, not a new strategy: the floor rule and every input are M07's. {N_PATHS:,} simulated paths per model, seed {SEED}. "
         "**Simulation results do not prove future outcomes.**", ""]
    for start, lab in ((1940, "1940-2025 (headline history)"), (1928, "1928-2025 (with the Great Depression)")):
        r = runs[start]
        g, h = r["gjr"], r["hmm"]
        L += [f"## {lab}", "",
              f"Data: {r['months']:,} monthly returns of the S&P 500 price index; volatility {r['month_vol']:.1%} a year. Evidence that volatility "
              f"clusters: the correlation between one month's squared move and the next is {r['acf_sq']:.2f} (returns themselves: {r['acf_ret']:.2f}).", "",
              f"**Like for like: the same average (6.95%) and the same volatility of a year ({r['results']['Block bootstrap (M07, every path)']['vol']:.1%}) "
              "in all three; only the pattern differs.**", "",
              "| Model | All payments funded | 2033 leftover: at least (95%) | At least (90%) | Median | 90th percentile | Mean |",
              "|---|---|---|---|---|---|---|"]
        row = lambda name, s: (f"| {name} | {s['funded']:.2%}" + (f" (+/- {1.96 * s['se']:.2%})" if s["se"] else "")
                               + f" | {money(s['q5'])} | {money(s['q10'])} | {money(s['q50'])} | {money(s['q90'])} | {money(s['mean'])} |")
        L += [row(name, s) for name, s in r["results"].items()]
        L += ["", "The yearly stock returns behind that table:", "",
              "| Model | Volatility of a year | A 1-in-100 year | A 1-in-1,000 year | Years worse than 2008 (-36.6%) | Years past the breach point (-47.4%) | Paths with such a year |",
              "|---|---|---|---|---|---|---|"]
        for name, s in r["results"].items():
            worst = f"{s['year_min']:.1%} (its worst year)" if not s["se"] else f"{s['year_p1']:.1%}"
            L.append(f"| {name} | {s['vol']:.1%} | {worst} | {'-' if not s['se'] else format(s['year_p01'], '.1%')} | {s['below_2008']:.2%} | {s['below_breach']:.3%} | {s['path_breach']:.2%} |")
        L += ["", "As fitted (the models' own, lower volatility; not like for like):", "",
              "| Model | Volatility of a year | All payments funded | At least (95%) | At least (90%) | Median | 90th percentile |", "|---|---|---|---|---|---|---|"]
        L += [f"| {name} | {s['vol']:.1%} | {s['funded']:.2%} | {money(s['q5'])} | {money(s['q10'])} | {money(s['q50'])} | {money(s['q90'])} |"
              for name, s in r["as_fitted"].items()]
        L += ["", f"Fitted GJR-GARCH (monthly): alpha {g['alpha']:.3f}, extra weight after a fall (gamma) {g['gamma']:.3f}, beta {g['beta']:.3f}; "
              f"persistence {g['persistence']:.3f} (a volatility shock halves in {g['half_life']:.0f} months); Student-t with {g['nu']:.1f} degrees of "
              f"freedom; long-run volatility {g['vol_annual']:.1%} a year.",
              f"Fitted regimes (monthly): calm months average {h['mu'][0]:+.2%} with volatility {h['sd'][0] * math.sqrt(12):.1%} a year and last "
              f"{h['months_calm']:.0f} months on average; turbulent months average {h['mu'][1]:+.2%} with volatility {h['sd'][1] * math.sqrt(12):.1%} "
              f"and last {h['months_turbulent']:.0f} months; {h['share_turbulent']:.0%} of months are turbulent in the long run.", ""]
    hd, dr = holdings(SIMS), direct()
    models = list(hd["rows"]["S&P 500 index"])
    L += ["## With our actual portfolio (1940-2025)", "",
          f"The market follows each model; our holdings follow the market as in the report's Table 2: beta {hd['beta_A']:.2f} and own volatility "
          f"{hd['sigma_A']:.1%} for today's holdings, {hd['beta_B5']:.2f} and {hd['sigma_B5']:.1%} once the five 2028 names take a third of the stock "
          f"sleeve; no alpha. The 2027 money is held in Table 1's mix ({hd['risky27']:.1%} in stocks and funds), then the floor rule.", "",
          "| Stock sleeve | Method | All payments funded | 2033 leftover: at least (95%) | At least (90%) | Median | 90th percentile |", "|---|---|---|---|---|---|---|"]
    for name, rows in hd["rows"].items():
        L += [f"| {name} | {m} | {s['funded']:.2%} | {money(s['q5'])} | {money(s['q10'])} | {money(s['q50'])} | {money(s['q90'])} |" for m, s in rows.items()]
    L += ["", "Harder case: the holdings' own swings grow with the market's volatility in that year (ASSUMPTION):", "",
          "| Stock sleeve | Method | All payments funded | At least (95%) | At least (90%) | Median |", "|---|---|---|---|---|---|"]
    for name, rows in hd["own_swings_with_market"].items():
        if name != "S&P 500 index":
            L += [f"| {name} | {m} | {s['funded']:.2%} | {money(s['q5'])} | {money(s['q10'])} | {money(s['q50'])} |" for m, s in rows.items()]
    L += ["", f"Harder case: beta and own volatility measured over {hd['months15']} months ({dr['first']} to {dr['last']}) instead of 60: "
          f"today's holdings beta {hd['beta_A15']:.2f}, own volatility {hd['sigma_A15']:.1%}; with the five names {hd['beta_B515']:.2f} and "
          f"{hd['sigma_B515']:.1%} (today's weights applied backwards, ASSUMPTION; the earlier years include the holdings' wilder past):", "",
          "| Stock sleeve | Method | All payments funded | At least (95%) | At least (90%) | Median |", "|---|---|---|---|---|---|"]
    for name, rows in hd["measured_15_years"].items():
        L += [f"| {name} | {m} | {s['funded']:.2%} | {money(s['q5'])} | {money(s['q10'])} | {money(s['q50'])} |" for m, s in rows.items()]
    L += ["", f"### Fitting the model to the portfolio's own history directly (diagnostic; {dr['first']} to {dr['last']})", "",
          "The same GJR-GARCH fitted to the monthly returns of today's risky mix itself and to the S&P 500 over the same months:", "",
          "| Series | Months | Volatility a year | Worst month | Weight on a fall (gamma) | Persistence | Tail (degrees of freedom) | Fit at the edge of its range |",
          "|---|---|---|---|---|---|---|---|"]
    for name, d in dr["series"].items():
        g = d["fit"]
        L.append(f"| {name} | {d['months']} | {d['vol']:.1%} | {d['worst_month']:.1%} | {g['gamma']:.2f} | {g['persistence']:.2f} | {g['nu']:.1f} | "
                 f"{'yes' if d['at_edge'] else 'no'} |")
    L += ["", "Reading: over the same months our mix was more volatile than the index and had fatter tails. But 189 months with no 2008 "
          "are too few to pin the model down: the fit for our mix stops at the edge of its allowed range, and a simulation from it is not "
          "stable. So the portfolio results above use the long-history market models with our holdings' measured beta and own swings, and "
          "this direct fit is not simulated."]
    L += ["", "## Reading", "",
          "- The bootstrap's 100.00% (1940-2025) means no year in that history, shifted to our base case, is bad enough to break the floor. "
          "The two models can produce worse years than any in the sample, so their funded share is the fairer statement of the tail risk.",
          "- The leftover percentiles test whether the co-sponsor range depends on the simulation method.",
          "- Limits: fitted parameters are estimates (their uncertainty is not simulated); the price index stands in for total returns in the "
          "volatility pattern; yearly rebalancing; one index."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "M07_vol_models_summary.md").write_text("\n".join(L) + "\n")
    (OUT / "M07_vol_models.json").write_text(json.dumps({**{str(k): v for k, v in runs.items()}, "holdings": hd, "direct": dr}, indent=1))
    print("\n".join(L))


if __name__ == "__main__":
    main()
