"""Streamlit dashboard for delivery triage decisions."""

from pathlib import Path

import streamlit as st

from triage import build_decisions, load_attempts


DATA_PATH = Path(__file__).resolve().parent / "data" / "p1_delivery_attempts.csv"


def main():
    st.title("Delivery Triage")

    attempts = load_attempts(DATA_PATH)
    decisions = build_decisions(attempts)

    hubs = sorted(decisions["hub"].dropna().unique())
    selected_hub = st.selectbox("Hub", ["All hubs", *hubs])
    actions = sorted(decisions["decision"].dropna().unique())
    selected_action = st.selectbox("Action", ["All actions", *actions])

    filtered = decisions.copy()
    if selected_hub != "All hubs":
        filtered = filtered[filtered["hub"] == selected_hub]
    if selected_action != "All actions":
        filtered = filtered[filtered["decision"] == selected_action]

    counts = filtered["decision"].value_counts()
    st.subheader("Decision counts")
    st.write({decision: int(count) for decision, count in counts.items()})

    st.subheader("Shipment decisions")
    st.dataframe(
        filtered.rename(
            columns={
                "shipment_id": "Shipment",
                "hub": "Hub",
                "decision": "Decision",
                "reason": "Reason",
                "history": "Attempt history",
            }
        )[["Shipment", "Hub", "Decision", "Reason", "Attempt history"]],
        use_container_width=True,
        hide_index=True,
    )


if __name__ == "__main__":
    main()
