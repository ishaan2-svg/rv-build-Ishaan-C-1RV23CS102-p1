# Delivery Triage

This small Streamlit app reviews delivery attempts and suggests whether a shipment should be retried, returned, or escalated to support.

## Install

Install the project dependencies from the repository root:

```bash
pip install -r requirements.txt
```

## Run the app

Start the dashboard with:

```bash
streamlit run app.py
```

Then open [http://localhost:8501](http://localhost:8501) in your browser.

## Run tests

Run the automated checks with:

```bash
pytest
```

## Decision rules

The rules behind each recommendation, including retry limits, payment handling, and edge cases, are documented in [ASSUMPTIONS.md](ASSUMPTIONS.md). The app uses those rules through `triage.py`; filtering the dashboard only narrows what is shown and does not change any decision.
