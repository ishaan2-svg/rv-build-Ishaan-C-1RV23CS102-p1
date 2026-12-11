"""Delivery-attempt triage rules."""

from pathlib import Path

import pandas as pd


MAX_RETRIES = 3
REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_ATTEMPTS_PATH = REPO_ROOT / "data" / "p1_delivery_attempts.csv"


def _clean_text(value):
    """Return stripped text, treating missing values as an empty string."""
    return "" if pd.isna(value) else str(value).strip()


def _normalise_outcome(value):
    return _clean_text(value).upper().replace(" ", "_").replace("-", "_")


def load_attempts(path=DEFAULT_ATTEMPTS_PATH):
    """Load and clean delivery attempts from a repository-relative CSV path."""
    df = pd.read_csv(Path(path))
    for column in df.select_dtypes(include="object").columns:
        df[column] = df[column].map(_clean_text)
    df["outcome"] = df["outcome"].map(_normalise_outcome)
    return (
        df.drop_duplicates()
        .sort_values(["shipment_id", "attempted_at"], kind="stable")
        .reset_index(drop=True)
    )


def _payment_mode(attempts):
    modes = {_clean_text(row.get("payment_mode")).upper() for row in attempts}
    modes.discard("")
    return next(iter(modes)) if len(modes) == 1 else "INCONSISTENT"


def _close_out(cause, payment):
    if payment == "PREPAID":
        return "ESCALATE", f"{cause}. Prepaid, so support must arrange the refund"
    if payment == "COD":
        return "RETURN", f"{cause}. COD, nothing to refund"
    return "ESCALATE", "Payment mode inconsistent, verify before returning or refunding"


def decide(attempts):
    """Return ``(action, reason)`` for one shipment's time-sorted attempts.

    The function does not mutate its input and accepts hand-made attempt dicts as
    well as records produced by :func:`load_attempts`.
    """
    if not attempts:
        return None, None

    outcomes = [_normalise_outcome(row.get("outcome")) for row in attempts]
    latest = outcomes[-1]
    payment = _payment_mode(attempts)

    if latest == "DELIVERED":
        return None, None
    if "DELIVERED" in outcomes:
        later_attempts = len(outcomes) - 1 - max(i for i, value in enumerate(outcomes) if value == "DELIVERED")
        return "ESCALATE", f"Conflicting record: marked delivered, but {later_attempts} later attempt(s) logged"
    if latest == "DAMAGED":
        return "ESCALATE", "Parcel damaged, support to handle claim"
    if latest == "LOST_IN_TRANSIT":
        return "ESCALATE", "Parcel lost in transit, trace and arrange replacement or refund"
    if latest not in {"REFUSED", "CUSTOMER_UNREACHABLE", "ADDRESS_ISSUE"}:
        return "ESCALATE", f"Unknown outcome: {latest}"
    if latest == "REFUSED":
        return _close_out("Refused", payment)
    if latest == "CUSTOMER_UNREACHABLE":
        retries_used = len(attempts) - 1
        if retries_used < MAX_RETRIES:
            return "RETRY", f"Unreachable, retry {retries_used + 1} of {MAX_RETRIES} tomorrow"
        return _close_out("Retries exhausted", payment)

    # ADDRESS_ISSUE
    if payment == "INCONSISTENT":
        return "ESCALATE", "Payment mode inconsistent, contact customer to correct the address"
    if payment == "PREPAID":
        return "ESCALATE", "Contact customer to correct the address; prepaid parcel"
    if outcomes.count("ADDRESS_ISSUE") > 1:
        return "ESCALATE", "Repeated address issue"
    if len(attempts) - 1 >= MAX_RETRIES:
        return _close_out("Retries exhausted", payment)
    return "RETRY", "Address issue, retry once tomorrow"


def _hub(attempts):
    for row in reversed(attempts):
        hub = _clean_text(row.get("hub"))
        if hub:
            return hub
    return "Unknown"


def build_decisions(df):
    """Build one triage decision per non-delivered shipment."""
    records = []
    for shipment_id, group in df.groupby("shipment_id", sort=True):
        attempts = group.to_dict("records")
        action, reason = decide(attempts)
        if action is not None:
            history = " -> ".join(_normalise_outcome(row.get("outcome")) for row in attempts)
            records.append({"shipment_id": shipment_id, "hub": _hub(attempts),
                            "decision": action, "reason": reason, "history": history})
    return pd.DataFrame(records, columns=["shipment_id", "hub", "decision", "reason", "history"])
