from defi_risk.replay import *
import pytest


@pytest.fixture(scope="module")
def study():
    return build()


def test_coverage(study):
    for case in study["cases"]:
        assert len(case["samples"]) == 21
        for r in case["samples"]:
            assert r["lt"] == [D(".92"), D(".915")] and r["cooldown"] == 604800
            assert r["sources"][0] != r["sources"][1]
            assert r["prices"][1] == r["conversion"]
            assert r["aave"]["active"] and r["usdc"]["borrow"]
    assert study["cases"][-1]["block"] == 23549869


def test_observed(study):
    ev = study["evidence"]
    assert len(ev["liquidations"]) == 2 and ev["morpho"] == 0
    for x in ev["liquidations"]:
        assert x["pre"] < 1 and abs(x["pre"] - x["reconstructed"]) < D(".00005")
    assert len(ev["swaps"]) == 6 and max(abs(x["error_bp"]) for x in ev["swaps"]) < D(
        ".001"
    )


def test_causal(study):
    rows = study["cases"][-1]["samples"][3:16]
    for policy in POLICIES:
        base = simulate(rows, policy)
        future = rows[:4] + [dict(x, gas=x["gas"] * 2) for x in rows[4:]]
        assert base["trace"][:3] == simulate(future, policy)["trace"][:3]
        changed = [rows[0], dict(rows[1], base_gwei=D(999))] + rows[2:]
        assert not simulate(changed, policy)["trace"][0]["success"]
        assert (
            simulate(changed, policy)["trace"][0]["route"] == base["trace"][0]["route"]
        )
        assert simulate(rows, policy, cash=D(0))["remaining"] == 200000


def test_conservation(study):
    for case in study["cases"]:
        for result in case["policies"]:
            seen = set()
            cash = D(30000)
            for e in result["trace"]:
                assert cash == e["cash_before"] and e["fill"] > e["decide"]
                cash -= e["gas"]
                if e["success"]:
                    assert e["repay"] <= cash and e["hf"] >= 1
                    cash += e["bid"] - e["repay"]
                    key = e["route"], e["segment"]
                    assert key not in seen
                    seen.add(key)
                assert abs(cash - e["cash_after"]) < D("1e-16")
                cash = e["cash_after"]
            assert len(seen) == 8 and result["remaining"] == 0
            equity = case["samples"][3]["conversion"] * 40000 + 30000
            assert abs(equity - cash - result["loss"]) < D("1e-16")


def test_hypotheses(study):
    event = study["cases"][-1]
    assert event["overstatement"] == D("14.451610")
    assert event["gaps"][0]["seconds"] == 6300
    assert event["policies"][0]["loss"] == event["policies"][3]["loss"]
    assert event["sizes"]["Liquidity"]["loss"] > event["sizes"]["TVL"]["loss"]
    assert event["sensitivity"]["100 gwei"]["remaining"] == 25000
    assert event["sensitivity"]["250 gwei"]["seconds"] == 9000
