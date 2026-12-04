"""m07.exact: the full enumeration of M07's block bootstrap (4 Dec 2026)."""
import pytest

from m07 import exact as mx
from m07 import sim as ms


def test_every_path_is_listed_once():
    n = len(ms.history(1940))
    paths = mx.paths(1940)
    assert len(paths) == n * n == 7396
    assert all(len(p) == 6 for p in paths)
    assert len({tuple(p) for p in paths}) == n * n


def test_blocks_are_consecutive_years_and_wrap():
    s = ms.shifted(ms.history(1940), ms.ARITH["BASE"])
    n = len(s)
    last = mx.paths(1940)[(n - 1) * n]            # block starting in the last year, then year 0
    assert last[:5] == [s[n - 1], s[0], s[1], s[2], s[3]] and last[5] == s[0]


def test_each_year_averages_the_base_case():
    paths = mx.paths(1940)
    for k in range(6):
        assert sum(p[k] for p in paths) / len(paths) == pytest.approx(ms.ARITH["BASE"], abs=1e-12)


def test_at_least_is_the_largest_value_met_by_that_share():
    xs = list(range(1, 21))                       # 20 equally likely outcomes
    assert mx.at_least(xs, 0.95) == 2             # 19 of 20 are 2 or more
    assert mx.at_least(xs, 0.90) == 3
    assert mx.share_at_least(xs, mx.at_least(xs, 0.95)) >= 0.95
    assert mx.share_at_least(xs, 3) == 0.90


def test_headline_results():
    d = mx.from_2027(1940)
    assert d["funded"] == 1.0
    assert mx.at_least(d["left"], 0.95) == pytest.approx(27571, abs=1)
    assert ms.q(d["left"], 0.5) == pytest.approx(200284, abs=1)
    assert mx.share_at_least(d["left"], 50_000) == pytest.approx(0.8941, abs=1e-4)


def test_minimum_from_2031_scales_with_the_cushion():
    floor31 = ms.floor(2031, ms.BOND_YIELD, ms.MARGIN)
    a = mx.at_least(mx.from_2031(1940, floor31 + 100_000)["left"], 0.95)
    b = mx.at_least(mx.from_2031(1940, floor31 + 200_000)["left"], 0.95)
    assert b == pytest.approx(2 * a, rel=1e-9)
    need = mx.balance_for_minimum(1940, 50_000, 0.95)
    assert mx.at_least(mx.from_2031(1940, need)["left"], 0.95) >= 50_000 > mx.at_least(mx.from_2031(1940, need - 5)["left"], 0.95)


def test_holdback_cover_is_consistent():
    hc = mx.holdback_cover()
    assert hc["bonds_p50"] + hc["buy_p50"] == pytest.approx(hc["reserve"])
    assert hc["reserve"] == pytest.approx(401623.40, abs=0.01)
    ys = sorted(hc["yields"], reverse=True)                      # from the highest yield down
    for y in ys:
        c = hc["yields"][y]["cover"]
        assert c[0.05] <= c[0.10] <= c[0.20]                     # a larger hold-back never covers fewer paths
        assert hc["yields"][y]["short"] == 0                     # the reserve is completed in every path
    for a, b in zip(ys, ys[1:]):                                 # a lower yield never covers more paths
        assert hc["yields"][b]["cover"][0.10] <= hc["yields"][a]["cover"][0.10]
    assert hc["yields"][0.04]["cover"][0.10] == pytest.approx(0.955, abs=0.001)


def test_capped_sizes_share_the_money_above_a_maximum():
    pytest.importorskip("numpy")
    from m07.holdings import capped_sizes
    assert capped_sizes(100, {"a": None, "b": None}) == {"a": 50, "b": 50}
    s = capped_sizes(100, {"a": 10, "b": 40, "c": None})         # a is capped, then b, c takes the rest
    assert s == {"a": 10, "b": 40, "c": 50}
    assert sum(capped_sizes(90, {"a": 10, "b": None, "c": None}).values()) == 90
