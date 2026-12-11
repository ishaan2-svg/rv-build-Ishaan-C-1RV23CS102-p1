from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from triage import build_decisions, decide, load_attempts


def attempt(outcome, payment="COD", hub="HUB"):
    return {"outcome": outcome, "payment_mode": payment, "hub": hub}


def test_unreachable_retries_and_close_outs():
    assert decide([attempt("CUSTOMER_UNREACHABLE")])[0] == "RETRY"
    assert decide([attempt("CUSTOMER_UNREACHABLE")] * 3)[0] == "RETRY"
    assert decide([attempt("CUSTOMER_UNREACHABLE")] * 4) == ("RETURN", "Retries exhausted. COD, nothing to refund")
    assert decide([attempt("CUSTOMER_UNREACHABLE", "PREPAID")] * 4)[0] == "ESCALATE"


def test_refused_and_latest_outcome_wins():
    assert decide([attempt("REFUSED")])[0] == "RETURN"
    assert decide([attempt("REFUSED", "PREPAID")])[0] == "ESCALATE"
    assert decide([attempt("REFUSED"), attempt("CUSTOMER_UNREACHABLE")])[0] == "RETRY"


def test_terminal_and_conflicting_outcomes():
    assert decide([attempt("DAMAGED")])[0] == "ESCALATE"
    assert decide([attempt("DELIVERED")]) == (None, None)
    action, reason = decide([attempt("DELIVERED"), attempt("CUSTOMER_UNREACHABLE")])
    assert action == "ESCALATE" and "1 later attempt" in reason


def test_address_payment_unknown_and_normalisation():
    assert decide([attempt("ADDRESS_ISSUE")] * 3)[0] == "ESCALATE"
    assert decide([attempt("ADDRESS_ISSUE", "PREPAID")])[0] == "ESCALATE"
    assert decide([attempt("ADDRESS_ISSUE")])[0] == "RETRY"
    assert decide([attempt("REFUSED", "COD"), attempt("REFUSED", "PREPAID")])[0] == "ESCALATE"
    assert decide([attempt("LOST_IN_TRANSIT")])[0] == "ESCALATE"
    assert decide([attempt("MYSTERY")])[0] == "ESCALATE"
    assert decide([attempt(" customer unreachable")])[0] == "RETRY"


def test_loader_deduplicates_and_blank_hub_is_unknown(tmp_path):
    csv = tmp_path / "attempts.csv"
    csv.write_text("shipment_id,attempted_at,outcome,hub,payment_mode\nS1,2026-01-01, CUSTOMER UNREACHABLE ,,COD\nS1,2026-01-01, CUSTOMER UNREACHABLE ,,COD\n")
    df = load_attempts(csv)
    assert len(df) == 1
    result = build_decisions(df).iloc[0]
    assert result["hub"] == "Unknown"
    assert result["decision"] == "RETRY"


def test_real_csv_expected_decisions_and_delivered_exclusions():
    root = Path(__file__).resolve().parents[1]
    decisions = build_decisions(load_attempts(root / "data" / "p1_delivery_attempts.csv")).set_index("shipment_id")
    expected = {"SF2001": "RETURN", "SF1005": "RETURN", "SF1010": "ESCALATE",
                "SF2002": "ESCALATE", "SF2006": "ESCALATE", "SF1017": "ESCALATE"}
    for shipment_id, decision in expected.items():
        assert decisions.loc[shipment_id, "decision"] == decision
    assert "SF1002" not in decisions.index
