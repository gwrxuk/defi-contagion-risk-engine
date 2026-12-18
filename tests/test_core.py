import json
from pathlib import Path
from defi_risk.models import *
from defi_risk.stress import *
from defi_risk.unwind import *
from defi_risk.limits import *
from defi_risk.graph import dependencies

ps, c = read(json.loads(Path("fixtures/snapshot.json").read_text()))
m = scenarios()["Moderate"]
flat = Shock(depth=D(10000000), fee=D(0), apr=D(0), yield_rate=D(0))


def test_stress():
    losses = [
        1000000 - uniform(D(5000000), 4000000, D(i) / 100) for i in (0, 5, 10, 20, 25)
    ]
    assert losses == [0, 250000, 500000, 1000000, 1250000]
    a = assess(ps, flat, c)
    assert a["equity"] == a["executable_nav"] == 1450000
    assert assess(ps, replace(flat, debt_move=D(".1")), c)["loss"] == 400000
    assert assess(ps, m, c)["hf"] == a["hf"] and assess(ps, m, c)["exit_price"] < 1
    assert hf([(100, D(".8")), (50, D(".4"))], [60, 40]) == 1
    assert quote(100, m.depth, m)[1] == D("94.905")
    assert dependencies(ps)[0]["pool / Joint"] == 5000000


def test_accounting():
    assert assess(ps, m, c)["capacity"] == 3000000 < assess(ps, m, c, True)["capacity"]
    for policy in POLICIES:
        r = run(ps, replace(m, refill=D(0)), c, policy)
        money = c
        left = m.depth
        for a in r["trace"]:
            if a["event"] == "sale":
                money -= a["repay"]
                left -= a["size"]
                assert money >= 0 and left == a["left"] >= 0 and a["after_hf"] >= 1
                money += a["out"]
                assert money == a["cash_after"]
                assert abs(a["debt_before"] - a["repay"] - a["debt_after"]) < D("1e-18")
        assert r["exited"] == 3000000 and r["exit_days"] is None
        assert r["equity"] == money - r["debt"]
    r = run(ps, m, c)
    assert abs(r["loss"] - r["execution"] + r["carry"]) < D("1e-18")


def test_search():
    pair = (Position("A", D(100), D(80)), Position("B", D(100), D(60)))
    s = replace(flat, steps=2, lot=D(100), apr=D(".365"))
    r = run(pair, s, D(100))
    assert r["leaves"] == 2 and r["order"] == "AB" and r["loss"] == D(".06")
    assert run(pair, s, D(60))["order"] == "BA"
    assert run(pair, replace(s, apr=D(0)), D(100))["order"] == "AB"
    assert run(ps, m, D(0))["status"] == "no feasible unwind"
    assert run(ps, m, D(390000))["order"][0] == "B"


def test_lag():
    r = run(ps, scenarios()["Severe"], c)
    assert r["max_before_liquidation"] == 1000000 and r["penalty"] > 0
    assert any(a["event"] == "liquidation" and a["t"] == 2 for a in r["trace"])
    assert redeem(ps, m, c)["settled"] == 500000
    assert redeem(ps, replace(m, delay=0), c)["days"] == 10


def test_rates():
    assert rates(1, D(".05"), 1) == (D(".05"), None)
    assert rates(5, D(".05"), D(".0625")) == (0, D(".0625"))
    assert hold(ps, m, 0)["carry"] == 0
    assert hold(ps, flat, 2, (1, D(".365")))["carry"] == -4000
    assert hold(ps, scenarios()["Negative"])["first_trigger_day"] is not None


def test_limits():
    b = cap(ps, c, m)
    assert b["cap"] > 0 and not b["grid"][b["cap"] // 100000 - 1]["fail"]
    assert all(x["fail"] for x in b["grid"][b["cap"] // 100000 :])
    assert cap(ps, D(390000), m)["cap"] == 0
    assert alerts(assess(ps, m, c), c, None)[-1]["trigger"] == "age seconds"
    assert alerts(assess(ps, m, c), c, 901)[-1]["trigger"] == "age seconds"


def test_sensitivity_and_trim():
    rows = {x["case"]: x for x in sensitivities(ps, c)}
    assert [
        rows[k]["cap"] for k in ("Base", "No refill", "Depth 80% cut", "Depeg 10%")
    ] == [1900000, 1700000, 1000000, 900000]
    plan = trim_plan(ps, m, c, 1900000)
    assert plan["days"] == 7 and plan["sold"] == 3100000
    assert rows["Cash 390k"]["first"] == "B" and rows["Oracle now"]["cap"] == 0


def test_liquidation_book():
    one = (Position("A", D(100), D(85)),)
    s = replace(flat, oracle=D(".1"), steps=1)
    r = run(one, s, D(0))
    a = r["trace"][0]
    assert a["paid"] == 85 and a["penalty"] == D("4.25")
    assert abs(a["seized"] * D(".9") - a["paid"] - a["penalty"]) < D("1e-20")
    assert r["equity"] == 100 - a["seized"] and r["debt"] == 0


def test_cli(tmp_path):
    import subprocess, sys

    cli = [sys.executable, "-m", "defi_risk.cli"]
    src = tmp_path / "fixture.json"
    subprocess.run(
        cli + ["snapshot", "--mode", "fixture", "--out", str(src)], check=True
    )
    subprocess.run(
        cli + ["stress", "--snapshot", str(src), "--out", str(tmp_path)], check=True
    )
    report = json.loads((tmp_path / "report.json").read_text())
    assert (
        report["sizing"]["cap"] == 1900000
        and "OFFLINE" in (tmp_path / "report.md").read_text()
    )


def test_deficit_accrues_through_horizon():
    s = replace(flat, oracle=D(".5"), penalty=D(0), apr=D(".365"))
    r = run((Position("A", D(100), D(80)),), s, D(0))
    assert r["debt"] == D("30.30") and r["loss"] == D("50.30")
