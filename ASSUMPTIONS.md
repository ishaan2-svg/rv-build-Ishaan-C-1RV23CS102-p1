# Assumptions

1. **Retry limit:** “retried at most 3 times” means 1 original attempt plus up to 3 retries, so a shipment can have at most 4 attempts. Retries used are attempts so far minus 1. This is kept as a single constant.
2. **Unit of decision:** There is one decision per shipment, not per row. Rows are grouped by `shipment_id` and sorted by `attempted_at`.
3. **Latest outcome wins:** If outcomes differ across attempts, such as refused and then unreachable, the most recent attempt decides.
4. **Data cleaning:** Outcomes are trimmed and uppercased, so a value such as “ customer unreachable” is normalised. Exact duplicate rows are dropped, and a blank hub becomes “Unknown”.
5. **Hub:** A shipment’s hub is the hub on its latest attempt, falling back to the most recent non-blank hub.
6. **Delivered:** If the last attempt is `DELIVERED`, the shipment is excluded. If `DELIVERED` is followed by any later attempt, the record is contradictory, so it is escalated to support with the reason “Conflicting record”.
7. **Damaged:** Always escalate to support.
8. **Refused:** The brief sends refused parcels back to the seller. I treat refused as a close-out, so COD goes back to the seller as the brief says, but PREPAID goes to support to arrange a refund because the customer has already paid. This deliberately overrides the brief for prepaid parcels.
9. **Unreachable:** Retry tomorrow while retries remain. Once retries are used up, it becomes a close-out.
10. **Close-out rule (parcel is not delivered and no retries or recovery remain):** If payment is `PREPAID`, escalate to support to arrange a refund. If it is `COD`, return to seller. If the payment mode is inconsistent across attempts, escalate to support with “verify payment mode before returning or refunding”.
11. **Payment mode:** This belongs to the order, but it varies across attempts in the data. It is only resolved when it matters: at close-out and for address issues. Otherwise, it is ignored.
12. **Address issue:** The brief does not give this a special rule. I do not retry a wrong address blindly. For `PREPAID`, escalate to support to correct the address. This assumes support can correct the address and re-dispatch; if support can only issue refunds, prepaid address issues should become a refund case instead. For `COD`, after the first address issue, retry once. If the address issue happens a second time, escalate to support. If retries are exhausted, it is a close-out. If the payment mode is inconsistent, escalate.
13. **Unknown outcomes:** For example, `LOST_IN_TRANSIT` or any unrecognised value. Escalate to support and show the raw value. `LOST_IN_TRANSIT` gets its own reason: “trace parcel, arrange replacement or refund”.
14. **`cod_amount`:** This is not used because it is blank or 0 on some `COD` rows.
15. **Time-based rules:** There are no time-based rules, such as stale attempts, because the brief does not ask for them.
16. **Same-timestamp attempts:** If two attempts for a shipment have the same timestamp, their order comes from the file order. The later row is treated as the latest attempt.
17. **Earlier damaged or refused, then a later different outcome:** The latest outcome still wins, as in item 3. An earlier damaged or refused attempt does not force an escalation by itself. This is a known trade-off.
