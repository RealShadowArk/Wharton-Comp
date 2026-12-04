"""m07.vol: the GARCH and regime-switching check on M07 (4 Dec 2026). Skipped where numpy or scipy is missing."""
import math

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("scipy")

from m07 import sim as ms  # noqa: E402
from m07 import vol  # noqa: E402


def test_plan_matches_m07_path_by_path():
    rng = np.random.default_rng(1)
    R = rng.normal(0.07, 0.25, size=(6, 300))                    # wide enough to break the floor in some paths
    w, left, ok = vol.plan(R)
    rows = ms.simulate([list(R[:, i]) for i in range(R.shape[1])])
    assert not all(r["success"] for r in rows) and any(r["success"] for r in rows)
    for i, r in enumerate(rows):
        assert w[i] == pytest.approx(r["value_2033"])
        assert left[i] == pytest.approx(r["leftover"])
        assert bool(ok[i]) == bool(r["success"])


def test_yearly_sets_the_average_and_the_volatility():
    rng = np.random.default_rng(2)
    x = rng.normal(0.004, 0.05, size=(72, 20_000))
    R = vol.yearly(x)
    assert R.shape == (6, 20_000) and R.mean() == pytest.approx(vol.BASE, abs=1e-12)
    S = vol.yearly(x, vol=0.168)
    assert S.mean() == pytest.approx(vol.BASE, abs=1e-12) and S.std() == pytest.approx(0.168, rel=1e-4)


def test_regime_fit_finds_two_states_and_never_lowers_the_likelihood():
    rng = np.random.default_rng(3)
    state = np.repeat([0, 1, 0, 1, 0], [150, 40, 200, 30, 180])
    x = np.where(state == 0, rng.normal(0.01, 0.03, 600), rng.normal(-0.02, 0.09, 600))
    h = vol.hmm_fit(x)
    assert all(b >= a - 1e-8 for a, b in zip(h["lls"], h["lls"][1:]))
    assert h["sd"][0] < h["sd"][1] and h["mu"][0] > h["mu"][1]
    assert h["sd"][0] == pytest.approx(0.03, rel=0.2) and h["sd"][1] == pytest.approx(0.09, rel=0.3)
    assert all(sum(row) == pytest.approx(1.0) for row in h["P"])


def test_garch_simulation_has_the_long_run_variance():
    p = dict(mu=0.005, omega=2e-4, alpha=0.05, gamma=0.10, beta=0.80, nu=30.0)
    p["persistence"] = p["alpha"] + p["gamma"] / 2 + p["beta"]
    x = vol.gjr_simulate(p, 40_000, np.random.default_rng(4), months=24)
    assert x.var() == pytest.approx(p["omega"] / (1 - p["persistence"]), rel=0.05)
    assert x.mean() == pytest.approx(p["mu"], abs=5e-4)


def test_garch_fit_is_stationary_on_the_data():
    g = vol.gjr_fit(vol.monthly_log_returns(1940))
    assert 0 < g["persistence"] < 1 and g["nu"] > 2.5 and g["omega"] > 0
    assert vol.BREACH == pytest.approx(-0.4738)
    assert math.isfinite(g["loglik"])


def test_plan_holdings_matches_m07_holdings_path_by_path():
    from m07 import holdings as mh
    rng = np.random.default_rng(5)
    R, z = rng.normal(0.07, 0.20, size=(6, 200)), rng.standard_normal((6, 200))
    a, b, risky = (0.98, 0.075), (0.79, 0.080), 0.662
    w = vol.plan_holdings(R, z, a, b, risky)
    for i in range(R.shape[1]):
        assert w[i] == pytest.approx(mh.run(list(R[:, i]), list(z[:, i]), a, b, risky)[0])
    index = vol.plan_holdings(R, z, (1.0, 0.0), (1.0, 0.0), None)          # beta 1, no own swings, rule from 2027 = the index plan
    assert np.allclose(index, vol.plan(R)[0])


def test_vol_scale_keeps_the_average_own_variance():
    x = np.random.default_rng(6).normal(0, 0.05, size=(72, 5000))
    sc = vol.vol_scale(x)
    assert sc.shape == (6, 5000) and (sc ** 2).mean() == pytest.approx(1.0)
