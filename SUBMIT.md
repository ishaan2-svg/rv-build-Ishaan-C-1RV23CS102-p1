# SUBMIT

## 1. How to run

    pip install -r requirements.txt
    streamlit run app.py

Open http://localhost:8501

Tests: `pytest`

## 2. My first prompt

Tool: Claude (claude.ai)

Exact words:

> P1. Failed delivery triage
> Data files in this folder: `p1_delivery_attempts.csv`
> Our hubs log every delivery attempt. Some shipments fail because the customer is unreachable, the address is wrong, the customer refuses the parcel, or it arrives damaged. Each evening, the operations team needs to know what to do next with every shipment that isn't delivered yet.
> Build a small web app that reads the attempts file and decides the next action for each shipment: retry tomorrow, return to seller, or escalate to support. A shipment can be retried at most 3 times. Damaged parcels go to support. Refused parcels go back to the seller. The app must show the decision and reason for each shipment in the browser, with a filter by hub.
> this is the problem statement wt can be the potential ways to approach this problem. dont give me tool stack and all. just the business logic

## 3. Assumptions I made

Full list in `ASSUMPTIONS.md` (my first commit). The main calls:

- "Retried at most 3 times" means 1 original attempt plus up to 3 retries, so a shipment can have at most 4 attempts.
- Decisions are per shipment, not per row, and the latest attempt's outcome decides.
- Anything that would be returned to the seller goes to support instead if the parcel is prepaid, because the customer needs a refund. COD parcels go back to the seller.
- A wrong address is not retried blindly: prepaid goes to support to correct it, COD gets one retry, and a repeated address issue escalates.
- If a shipment is marked delivered but has a later attempt, the record is contradictory and goes to support.
- Unknown outcomes, such as `LOST_IN_TRANSIT`, go to support and show the raw value.
- Payment mode changes between attempts in the data, so it is only resolved when it matters (at close-out and for address issues). If it is inconsistent at that point, the shipment goes to support to verify.

## 4. One thing the AI got wrong and how I caught it

The AI gave me the command `git add . && git commit -m "..."`. It failed in my PowerShell with "The token '&&' is not a valid statement separator in this version", because my version of PowerShell doesn't support `&&`. I caught it from the error message. I fixed it by running the git commands one at a time (or joining them with `;`).

## 5. One bug I hit and how I fixed it

My first commit failed with "nothing added to commit but untracked files present". The file had been saved as `Assumptions.md`, but I was running `git add ASSUMPTIONS.md`, and git matches filenames by exact case. I found it from the "Untracked files" list in the error output, which showed the real name. Windows won't rename only the capitalisation in one step, so I renamed it twice (`Assumptions.md` to `temp.md`, then `temp.md` to `ASSUMPTIONS.md`), and then the commit worked.

## 6. What I would do with more time

- Confirm the open business rules with the ops team: whether "3 retries" means 3 or 4 attempts, and whether support can actually correct an address and re-dispatch.
- Use proof of delivery, if the system has it, to settle delivered-then-attempted conflicts instead of always escalating them.
- Add a staleness check, so shipments whose last attempt is many days old are escalated instead of "retry tomorrow".
- Sort the table by urgency, and flag rows with inconsistent payment mode or hub data.
- Add a CSV export of the daily decisions.