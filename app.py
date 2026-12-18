import json
from pathlib import Path
from datetime import UTC, datetime
from dataclasses import replace, asdict
import streamlit as st
import pandas as pd
from defi_risk.models import D, read, scenarios
from defi_risk.report import build, evaluate
from defi_risk.limits import Limits, cap
from defi_risk.graph import dependencies
from defi_risk.unwind import trim_plan

st.set_page_config(page_title="Shared exits", layout="wide")
st.title("Shared exits / sUSDe")
st.caption("Different protocols. Shared dependencies. One risk exposure.")
mode = st.sidebar.radio(
    "Evidence", ["HISTORICAL REPLAY", "OFFLINE FIXTURE", "LIVE SNAPSHOT"]
)
st.subheader(mode)
if mode == "HISTORICAL REPLAY":
    from defi_risk.replay_view import display

    display()
    st.stop()


def frame(rows):
    return pd.DataFrame(
        [
            {
                k: float(v) if isinstance(v, D) else v
                for k, v in row.items()
                if not isinstance(v, (list, dict))
            }
            for row in rows
        ]
    )


def metrics(items):
    for col, (k, v) in zip(st.columns(len(items)), items):
        col.metric(k, v)


def usd(v):
    return f"${v:,.0f}"


if mode == "LIVE SNAPSHOT":
    path = Path("outputs/live.json")
    if not path.exists():
        st.warning("No saved snapshot. Run the live CLI.")
        st.stop()
    live = json.loads(path.read_text())
    st.warning(
        "Saved block only · "
        + live["feasibility"]
        + " · No live sizing or executable NAV"
    )
    if live.get("asof"):
        age = (datetime.now(UTC) - datetime.fromisoformat(live["asof"])).total_seconds()
        st.write(
            f"Ethereum #{live['block']} · {live['asof']} · {age:,.0f}s old · "
            + ("stale" if age > 900 else "check feed timestamps")
        )
    st.write(live["warnings"])
    st.json(live.get("screen", {}))
    obs = live["observations"]
    if all(k in obs for k in ("sharePrice", "base", "conversion", "cooldown", "emode")):
        metrics(
            [
                (
                    "Oracle USD / share",
                    f"{obs['sharePrice']['value']/obs['base']['value']:.8f}",
                ),
                ("USDe / share", f"{obs['conversion']['value']/10**18:.8f}"),
                ("Cooldown seconds", str(obs["cooldown"]["value"])),
            ]
        )
        st.write("E-mode LTV, LT and bonus factor in bp", str(obs["emode"]["value"]))
        st.caption("USDe swaps below are a separate leg. No comparable sUSDe exit bid.")
    if live["quote"]:
        st.subheader("Curve · USDe → USDC only")
        st.caption(
            "Independent quote sizes, not additive. No verified share-to-cash execution."
        )
        st.table(
            [
                {
                    "USDe in": int(k),
                    "USDC out": float(v),
                    "USDC per USDe": float(v) / int(k),
                }
                for k, v in live["quote"]["points"].items()
            ]
        )
    st.dataframe(
        [
            dict(
                field=k,
                value=str(v["value"]),
                units=v["units"],
                contract=v["address"],
                asof=v["timestamp"],
            )
            for k, v in live["observations"].items()
        ]
    )
    st.download_button("Export observations", path.read_bytes(), "live.json")
    st.stop()


@st.cache_data
def baseline(snapshot):
    return build(snapshot)


@st.cache_data
def custom(snapshot, settings, cash, limits, days):
    ps, _ = read(snapshot)
    s = replace(scenarios()["Moderate"], **settings)
    l = Limits(**limits)
    sizing = cap(ps, cash, s, l)
    return evaluate(ps, cash, s, l, days), sizing, trim_plan(ps, s, cash, sizing["cap"])


snapshot = json.loads(Path("fixtures/snapshot.json").read_text())
ps, _ = read(snapshot)
data = baseline(snapshot)
st.caption(
    snapshot["asof"]
    + " · Synthetic accounts and quote curve · No market freshness or trade authorization"
)
sb = st.sidebar
sb.header("Custom stress")


def pct(name, x, top=100):
    return D(str(sb.slider(name + " (%)", 0.0, float(top), float(x), 0.1))) / 100


settings = dict(
    discount=pct("Market discount", 5, 50),
    oracle=pct("Oracle drop", 0, 50),
    lag=sb.slider("Oracle update day", 0, 11, 0),
    depth=D(6000000) * (1 - pct("Depth contraction", 50)),
    refill=D(sb.number_input("Daily replenishment", 0, 6000000, 250000, 50000)),
    debt_move=pct("Debt price rise", 0, 30),
    apr=pct("Borrow APR", 6, 150),
    yield_rate=pct("Share yield", 5),
    fee=pct("Sale fee", 0.1, 5),
    penalty=pct("Liquidation penalty", 5, 25),
    delay=sb.slider("Redemption delay (days)", 0, 30, 7),
)
days = sb.slider("Hold horizon (days)", 1, 365, 30)
cash = D(sb.number_input("Outside cash", 0, 5000000, 450000, 10000))
sb.header("Illustrative limits")
limits = dict(
    fraction=pct("Loss budget / $1m", 10),
    floor=D(str(sb.slider("Minimum HF", 1.0, 1.3, 1.03, 0.01))),
    utilization=pct("Depth utilization", 85),
    gap=pct("Quote gap limit", 4),
    reserve=D(sb.number_input("Opening cash floor", 0, 1000000, 400000)),
)
v, b, trim = custom(snapshot, settings, cash, limits, days)
a = v["joint"]
r = v["policies"][-1]
metrics(
    [
        ("Gross", usd(a["gross"])),
        ("Debt", usd(a["debt"])),
        ("Net before cash", usd(a["net"])),
        ("Opening equity incl. cash", usd(a["equity"])),
        ("Oracle HF", f"{a['hf']:.3f}"),
    ]
)
metrics(
    [
        ("Planning cap", usd(b["cap"])),
        ("Reduction", usd(b["reduce"])),
        ("Exit", str(r["exit_days"]) + " days" if r["exit_days"] else "Infeasible"),
        ("Terminal loss", usd(r["loss"])),
        ("Equity left", usd(r["equity"])),
    ]
)
st.info(
    f"Normal + custom · 40/60 at 5× · 10 days · budget {usd(limits['fraction']*1000000)} · binding {', '.join(b['binding'])}. First voluntary sale {r['order'][:1] or 'unavailable'} under the highest terminal equity order. Status: {r['status']}."
)
st.caption(
    "One proportional repayment and sale per day, up to $500k. A liquidation can precede sales. Review the trace before acting. Sizing excludes tactical gap and freshness gates."
)
tabs = st.tabs(
    ["Decision", "Execution", "Shared liquidity", "Carry", "Sensitivity", "Export"]
)
with tabs[0]:
    metrics(
        [
            ("Conversion NAV", usd(a["fundamental"])),
            ("Oracle NAV", usd(a["oracle_nav"])),
            ("Immediate exit NAV", usd(a["executable_nav"])),
            ("Unquoted", usd(a["unquoted"])),
        ]
    )
    st.caption(
        f"USD per opening dollar · oracle {a['oracle']:.4f} · executable average {a['exit_price'] if a['exit_price'] is not None else 'unavailable'} · unquoted size marked at zero for liquidity testing."
    )
    st.dataframe(frame(v["alerts"]), hide_index=True)
    st.subheader("Terminal loss by path · USD")
    st.caption(
        "Named paths use fixed baseline reserves and assumptions. Custom uses sidebar settings."
    )
    chart = {k: float(x["policies"][-1]["loss"]) for k, x in data["cases"].items()}
    chart["Custom"] = float(r["loss"])
    st.bar_chart(
        pd.DataFrame({"Path": list(chart), "Loss USD": list(chart.values())}),
        x="Path",
        y="Loss USD",
    )
with tabs[1]:
    st.dataframe(frame(v["policies"]), hide_index=True)
    choice = st.selectbox("Action trace", [x["policy"] for x in v["policies"]], index=3)
    st.dataframe(
        frame(next(x["trace"] for x in v["policies"] if x["policy"] == choice)),
        hide_index=True,
    )
    st.caption(
        "Leaves count eligible orders. Search exhausts work-conserving choices. Loss already includes seizure and execution costs."
    )
    st.subheader("Reduction to ceiling · risk first")
    st.write(trim["status"])
    if trim.get("days"):
        st.write(
            f"{trim['days']} days · excess sleeve loss {usd(trim['excess_loss'])}. Reprice remaining depth before relying on the ceiling."
        )
        st.dataframe(frame(trim["trace"]), hide_index=True)
    st.subheader("Gross sizing grid")
    st.dataframe(frame([dict(row, fail=", ".join(row["fail"])) for row in b["grid"]]))
with tabs[2]:
    totals, edges = dependencies(ps)
    st.write("100% of gross uses one pool and one feed. Factor totals overlap.")
    st.graphviz_chart(
        "digraph {rankdir=LR;" + "".join(f'"{x}" -> "{y}";' for x, y in edges) + "}"
    )
    st.table(totals)
    st.dataframe(frame([dict(view=k, **v[k]) for k in ["naive", "joint"]]))
    st.caption("Naive resets depth per account. Only joint consumes the pool once.")
with tabs[3]:
    st.write(
        "Simple annual equity carry and break-even debt APR",
        f"{v['annual']:.2%} / {v['break_even']:.2%}",
    )
    st.table(frame([v["hold"]]))
    st.caption(
        "First daily loss-budget or HF breach without trading. Empty means not reached."
    )
    st.write("Conditional par conversion after release and delay")
    st.table(frame([v["redemption"]]))
with tabs[4]:
    st.write("Fixed Moderate sensitivities · default limits")
    st.dataframe(frame(data["sensitivity"]), hide_index=True)
with tabs[5]:
    payload = dict(
        snapshot=snapshot,
        settings=settings,
        cash=cash,
        limits=asdict(Limits(**limits)),
        result=v,
        sizing=b,
        trim=trim,
        method=Path("outputs/method.md").read_text(),
    )
    st.download_button(
        "Export custom analysis and sources",
        json.dumps(payload, default=str, indent=2),
        "decision.json",
    )
    st.download_button(
        "Export baseline report", Path("outputs/report.md").read_text(), "report.md"
    )
