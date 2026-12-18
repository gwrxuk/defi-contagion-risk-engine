import json
from datetime import datetime, UTC
from pathlib import Path
import pytest
from defi_risk.adapters.aave import snapshot, tokens, PUBLIC
from defi_risk.models import read, D
from defi_risk.report import build


class Broken:
    def head(self):
        raise RuntimeError("secret")


class Replay:
    url = PUBLIC

    def __init__(self, stale=False):
        raw = json.loads(Path("fixtures/rpc_replay.json").read_text())
        self.values = {
            (v["address"], v["method"], tuple(v["args"])): v["value"]
            for v in raw["observations"].values()
        }
        self.stale = stale

    def head(self):
        return 1, 1, 0 if self.stale else int(datetime.now(UTC).timestamp())

    def call(self, chain, block, address, sig, args, out):
        return self.values[address, sig, args]


def test_rpc_failure():
    d = snapshot(rpc=Broken())
    assert "secret" not in str(d) and d["quote"] is None
    assert "cases" not in build(d)
    with pytest.raises(ValueError):
        read(d)


def test_screen():
    d = snapshot(rpc=Replay())
    assert d["pair_enabled"] and d["feasibility"] == "reject on capacity"
    assert d["quote"]["points"]["500000"] == D("244423.117733")
    assert d["share"]["supply_cap"] == 215000000
    assert tokens(1, 18) == D("1e-18") and tokens(1000001, 6) == D("1.000001")
    assert snapshot(rpc=Replay(True))["feasibility"].startswith("stale")


def test_infeasible_ltv_and_missing_quote():
    rpc = Replay()
    for key in list(rpc.values):
        if "getEModeCategoryCollateralConfig" in key[1]:
            rpc.values[key] = [8000, 9000, 10400]
        if "get_dy" in key[1] or "totalSupply" in key[1]:
            del rpc.values[key]
    d = snapshot(rpc=rpc)
    assert d["feasibility"].startswith("reject") and d["quote"] is None
