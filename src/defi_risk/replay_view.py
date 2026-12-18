from pathlib import Path
import json
import pandas as pd
import streamlit as st


def display():
    path = Path("outputs/replay/results.json")
    study = json.loads(path.read_text())
    st.caption(
        "Ethereum mainnet · 63 dated snapshots · archived contract calls and logs · hypothetical orders"
    )
    name = st.sidebar.selectbox(
        "Friday, UTC", [c["date"] for c in study["cases"][::-1]]
    )
    x = next(c for c in study["cases"] if c["date"] == name)
    p = x["policies"][-1]
    st.subheader("Aave V3 + Morpho Blue · sUSDe / USDC")
    st.write(
        "Two accounts use distinct oracles. Both can sell through the same Curve routes. The replay starts at 21:00 UTC with 100,000 shares per account and 30,000 USDC in outside cash."
    )
    for col, (label, value) in zip(
        st.columns(4),
        [
            ("Simulated loss", f"{float(p['loss']):,.0f} USDC"),
            ("Modeled gas", f"{float(p['gas']):,.0f} USDC"),
            ("Exit time", f"{p['seconds']/60:g} min"),
            ("Lowest HF", f"{float(p['min_hf']):.3f}"),
        ],
    ):
        col.metric(label, value)
    st.info(
        "October 10 finding · Joint and urgency-first tied. The main cost in this model was gas. A 100 gwei fee ceiling left 25,000 shares unsold after three hours."
    )
    obs, execution, limits, audit = st.tabs(
        ["Observed prices", "Counterfactual orders", "Sizing and gas", "Validation"]
    )
    with obs:
        full = st.checkbox("Include sparse pre-event and recovery samples")
        rows = [
            dict(
                UTC=r["utc"][:16].replace("T", " "),
                block=r["block"],
                Aave=float(r["prices"][0]),
                Morpho=float(r["prices"][1]),
                crvUSD=float(r["curves"][0][1]) / 25000,
                sDAI=float(r["curves"][1][1]) / 25000,
                base_gwei=float(r["base_gwei"]),
            )
            for r in x["samples"]
            if full or 0 <= r["offset"] <= 180
        ]
        data = pd.DataFrame(rows).set_index("UTC")
        st.write("USDC per share · 25,000-share contract quotes before gas")
        st.line_chart(data[["Aave", "Morpho", "crvUSD", "sDAI"]])
        st.write("Sampled Ethereum base fee · gwei")
        st.bar_chart(data[["base_gwei"]])
        st.dataframe(data)
        st.caption(
            "Samples shown in sequence. Outside the three-hour replay, spacing varies. A quote is not a fill."
        )

    def summary(r):
        return dict(
            loss_USDC=round(float(r["loss"]), 2),
            gas=round(float(r["gas"]), 2),
            bp=round(float(r["bp"]), 2),
            shares=int(r["shares"]),
            minutes=r["seconds"] / 60 if r["seconds"] else None,
            remaining=int(r["remaining"]),
            order=r["order"],
        )

    with execution:
        st.write(
            "Each order commits to a route at one sample and faces the next quote. Consumed segments stay unavailable."
        )
        st.table([dict(policy=r["policy"], **summary(r)) for r in x["policies"]])
        policy = st.selectbox(
            "Order history", [r["policy"] for r in x["policies"]], index=3
        )
        st.dataframe(
            next(r["trace"] for r in x["policies"] if r["policy"] == policy),
            hide_index=True,
        )
        st.caption(
            "A = Aave, M = Morpho. One 25,000-share sale per step. One failed attempt still costs gas."
        )
    with limits:
        st.write("Opening size · 1% of pool TVL versus a 25 bp pre-gas quote budget")
        st.table(
            [
                dict(rule=k, **(summary(r) if r else {"shares": 0}))
                for k, r in x["sizes"].items()
            ]
        )
        st.write(
            "Gas units multiplier or maximum fee · unfinished inventory marked at remaining depth"
        )
        st.table([dict(case=k, **summary(r)) for k, r in x["sensitivity"].items()])
    with audit:
        st.write(
            "October event only · Aave liquidations with sUSDe collateral, standard mode"
        )
        st.dataframe(study["evidence"]["liquidations"])
        st.write("First-leg swap checks against previous-block quotes")
        st.dataframe(study["evidence"]["swaps"])
        st.download_button(
            "Download replay and transaction references",
            path.read_bytes(),
            "results.json",
        )
        st.markdown(Path("outputs/replay/report.md").read_text())
