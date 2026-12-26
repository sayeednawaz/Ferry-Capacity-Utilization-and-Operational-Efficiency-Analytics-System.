# Ferry Capacity Utilization & Operational Efficiency Analytics

## Files
- `app.py` – Streamlit dashboard application
- `requirements.txt` – Python dependencies

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

The app loads the public GitHub CSV by default. You can also upload a CSV manually from the sidebar.

## Expected fields
- Timestamp
- Sales Count
- Redemption Count

## Important interpretation
The app calculates combined ticket-event activity (sales + redemptions). This is not necessarily a unique passenger count. Actual vessel capacity utilization requires vessel capacity and trip-level passenger load data.
