from dataclasses import asdict
import json
from .models import read, scenarios, D
from .graph import dependencies
from .stress import assess, rates, hold
from .unwind import run, redeem, POLICIES, trim_plan
from .limits import Limits, alerts, cap, sensitivities


def evaluate(ps, cash, s, l=Limits(), days=30):
    a = assess(ps, s, cash)
    naive = assess(ps, s, cash, True)
    policies = [run(ps, s, cash, p) for p in POLICIES]
    annual, be = rates(D(5), s.yield_rate, s.apr)
    return dict(
        inputs=asdict(s),
        joint=a,
        naive=naive,
        overstatement=naive["capacity"] - a["capacity"],
        loss_gap=a["loss"] - naive["loss"],
        annual=annual,
        break_even=be,
        hold=hold(ps, s, days, budget=l.capital * l.fraction, buffer=l.floor),
        redemption=redeem(ps, s, cash),
        alerts=alerts(a, cash, None, l),
        policies=policies,
    )


def build(snapshot):
    if snapshot["mode"] == "live":
        return dict(
            status="LIVE SNAPSHOT | no end-to-end execution evidence, sizing unavailable",
            snapshot=snapshot,
        )
    ps, c = read(snapshot)
    cases = {k: evaluate(ps, c, s) for k, s in scenarios().items()}
    sizing = cap(ps, c, scenarios()["Moderate"])
    return dict(
        status="OFFLINE FIXTURE | synthetic USD, no observed prices",
        snapshot=snapshot,
        limits=asdict(Limits()),
        dependencies=dependencies(ps),
        cases=cases,
        sizing=sizing,
        trim=trim_plan(ps, scenarios()["Moderate"], c, sizing["cap"]),
        sensitivity=sensitivities(ps, c),
        worst=max(x["policies"][-1]["loss"] for x in cases.values()),
    )


def fmt(x):
    if x is None:
        return "—"
    if isinstance(x, D):
        return f"{x:,.5f}" if abs(x) < 10 else f"{x:,.2f}"
    return str(x)


def table(rows, keys):
    return "\n".join(
        [" | ".join(keys), " | ".join(["---"] * len(keys))]
        + [" | ".join(fmt(r.get(k)) for k in keys) for r in rows]
    )


def markdown(data):
    if "cases" not in data:
        return (
            data["status"]
            + "\n\n"
            + json.dumps(data["snapshot"], indent=2, default=str)
        )
    m = data["cases"]["Moderate"]
    b = data["sizing"]
    lines = [
        "# Shared exits | quantitative decision report",
        data["status"] + " · " + data["snapshot"]["asof"],
        f"Normal + Moderate ceiling **${b['cap']:,}**. Cut ${b['reduce']:,}. Next grid point fails {', '.join(b['binding'])}. First full-exit sale **{m['policies'][-1]['order'][:1]}**. Worst Search loss among eight paths **${fmt(data['worst'])}**. No probabilities assigned.",
        "See [method and live evidence](method.md), [block reads](live.json) and [full traces and sizing grid](report.json). The live entry screen is separate.",
        "## Ten-day decisions · opening USD units",
        table(
            [dict(case=k, **v["policies"][-1]) for k, v in data["cases"].items()],
            "case status exit_days exited max_before_liquidation execution penalty residual debt min_hf equity loss".split(),
        ),
        "A dash means no full voluntary exit within the horizon. Equity includes outside cash. Execution includes discount, impact and fee. Penalty is embedded in seizure. Do not add it to loss.",
        "## Immediate marks · zero recovery on unquoted size for this liquidity test",
        table(
            [dict(case=k, **v["joint"]) for k, v in data["cases"].items()],
            "case fundamental oracle_nav hf exit_price capacity unquoted executable_nav shortfall loss".split(),
        ),
        f"Moderate naive capacity overstatement ${fmt(m['overstatement'])}. Immediate loss understatement ${fmt(m['loss_gap'])}. Neither quote bypasses pledged collateral.",
        "## Rate and redemption paths · no trading in hold test",
        table(
            [
                dict(
                    case=k,
                    annual=v["annual"],
                    break_even=v["break_even"],
                    **v["hold"],
                    settled=v["redemption"]["settled"],
                )
                for k, v in data["cases"].items()
            ],
            "case annual break_even days carry min_account_end first_trigger_day settled".split(),
        ),
        "Rates are fractions. Trigger is first daily carry loss ≥ $100k or HF < 1.03, dash if absent. Settled is opening size through a separate conditional redemption queue over ten days.",
        "## Moderate triggers · synthetic freshness unavailable",
        table(m["alerts"], "trigger observed threshold action".split()),
        "## Sensitivity · Moderate unless changed",
        table(
            data["sensitivity"],
            "case cap binding first loss penalty sold redeemed trigger_day".split(),
        ),
    ]
    for name, v in data["cases"].items():
        lines += [
            "## " + name + " · policy comparison",
            table(
                v["policies"],
                "policy order leaves exited execution impact fees penalty carry residual debt equity loss".split(),
            ),
        ]
    lines += [
        "## Moderate · winning trace",
        table(
            m["policies"][-1]["trace"],
            "t account cash_before repay size out cash_after left hf".split(),
        ),
    ]
    trim = data["trim"]
    if trim.get("days"):
        lines += [
            f"## Reduce to ceiling · {trim['days']} days · excess sleeve loss ${fmt(trim['excess_loss'])}",
            "Risk-first partial lots preserve the mix at completion. Loss on excess only excludes carry on the retained book. Refresh capacity and re-run sizing after each execution.",
            table(
                trim["trace"],
                "t account cash_before repay size out cash_after left hf".split(),
            ),
        ]
    return "\n\n".join(lines) + "\n"


def write(snapshot, out):
    out.mkdir(exist_ok=True, parents=True)
    data = build(snapshot)
    name = "report" if snapshot["mode"] == "fixture" else "live_report"
    (out / (name + ".json")).write_text(json.dumps(data, default=str, indent=2) + "\n")
    (out / (name + ".md")).write_text(markdown(data))
