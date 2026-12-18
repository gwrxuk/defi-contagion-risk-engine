from decimal import Decimal as D
import json
import pytest
from discovery import analyze as a


@pytest.fixture(scope="module")
def study():
    return a.analyze()


def pair(study, prefix, left):
    return next(
        x for x in study["pairs"] if x["right"].startswith(prefix) and x["left"] == left
    )


def test_frozen_panel(study):
    assert a.hashes() == a.read(a.BASE / "sha256.json")
    assert study["utc"] == "2026-12-17T23:42:35+00:00"
    assert len(study["markets"]) == 36
    assert len(study["crossCheck"]) == 18
    assert all(
        e[k] in study["nodes"] for e in study["edges"] for k in ["source", "target"]
    )


def test_shared_eth(study):
    p = pair(study, "0x94b823", "Comet:WETH")
    assert not p["sameOracle"]
    assert p["feedProxies"] == ["0xc0053f3fbccd593758258334dfce24c2a9a673ad"]
    assert p["aggregators"] == ["0xad88fc1a810379ef4efbf2d97ede57e306178e5a"]
    assert not pair(study, "0x94b823", "Aave:WETH")["feedProxies"]
    assert "Uni 500" in p["commonRoutes"]
    assert a.values("more")["WETH"] == 143071074643
    assert a.values("crosscheck")["price"] == 143071074643 * 10**16


def test_svr(study):
    registry = {x["name"]: x for x in study["ethUSD"]}
    assert len({x["aggregator"] for x in registry.values()}) == 3
    assert (
        registry["eth-usd"]["primary"] == "0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419"
    )
    for name in ("eth-usd-svr", "eth-usd-shared-svr"):
        row = registry[name]
        assert row["primary"] != row["secondary"]
        assert (
            study["nodes"][row["secondary"]]["reads"]["aggregator"] == row["aggregator"]
        )


def test_wbtc(study):
    for left in ("Comet:WBTC", "Aave:WBTC"):
        assert (
            "0xfdfd9c85ad200c506cf9e21f1fd8dd01932fbb23"
            in pair(study, "0x3a85e6", left)["feedProxies"]
        )
    assert (
        pair(study, "0x7e585a", "Comet:wstETH")["feedProxies"]
        == pair(study, "0x94b823", "Comet:WETH")["feedProxies"]
    )


def test_no_inactive_backup(study):
    m = next(x for x in study["markets"] if x["id"].startswith("0x09dc9e7"))
    reads = study["nodes"][m["oracle"]]["reads"]
    assert reads["currentOracle"] == reads["primaryOracle"]
    assert reads["backupOracle"] not in m["pricing"]
    assert not pair(study, "0x09dc9e", "Aave:WBTC")["feedProxies"]


def test_conversion_only(study):
    p = pair(study, "0x85c7f4", "Aave:sUSDe")
    assert not p["feedProxies"] and not p["aggregators"]
    assert p["conversion"] == ["0x9d39a5de30e57443bff2a8307a4256c8797a3497"]


def test_market_screens(study):
    rows = [m for m in study["markets"] if m["protocol"] == "Morpho Blue"]
    assert len(rows) == 26 and sum(m["resolved"] for m in rows) == 20
    assert all(m["debtUSDC"] > 0 and m["resolved"] for m in rows if m["screened"])
    assert not any(
        m["screened"] for m in study["markets"] if m["protocol"] == "Compound V2"
    )
    assert all(
        m["symbol"] != "WETH" and m["borrowPaused"]
        for m in study["markets"]
        if m["protocol"] == "Compound V2"
    )


def test_consumption(study):
    routes = {x["route"]: x for x in study["routes"] if x["asset"] == "WETH"}
    assert routes["Uni 500"]["overstatement"] == D("2481.898081")
    assert routes["Uni 3000"]["overstatement"] == D("219.282191")
    for x in study["routes"]:
        if x["accepted"]:
            assert x["joint"] == x["single"] + x["second"]
    assert not a.usable([10000, 4295128740, 0, 0])
    assert not a.usable(None)
    assert not any(
        x["accepted"]
        for x in study["routes"]
        if x["asset"] == "wstETH" and x["route"].startswith("Uni")
    )


def test_split(study):
    assert len(study["splits"]) == 41
    assert study["best"] == dict(low_fee=20, high_fee=180, out=D("285672.535062"))
    assert all(x["low_fee"] + x["high_fee"] == 200 for x in study["splits"])


def test_reproduction(study):
    assert json.loads(json.dumps(study, default=str)) == a.read(a.OUT / "graph.json")
    assert a.render(study) == (a.OUT / "report.md").read_text()
