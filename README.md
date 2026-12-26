# Ferry Capacity Utilization & Operational Efficiency Analytics

## Project overview
An operational analytics project using Toronto Island Ferry ticket activity records. The supplied project specification describes 15-minute interval data with `Timestamp`, `Sales Count`, and `Redemption Count`, covering the 2015–2025 study period.

## Completed work
- Data validation and cleaning
- Power BI dashboard with four pages: Operational Analysis, Executive Overview, Activity & Congestion Analysis, and Seasonal & Historical Analysis
- Streamlit application scaffold for interactive analysis of the cleaned CSV

## Remaining / included deliverables
- Research paper PDF
- Executive summary PDF
- Project explanation video narration
- This GitHub documentation

## Dataset
Upload a CSV containing:
- `Timestamp`
- `Sales Count`
- `Redemption Count`

The Streamlit app accepts common capitalization and underscore variations for these column names.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Then upload the cleaned CSV in the sidebar.

## Measures and interpretation
`Total Activity = Sales Count + Redemption Count` is an activity proxy. It is not necessarily a unique passenger count: the same person may appear in both sales and redemption records, depending on the source's event definitions.

`Redemption Pressure Ratio = Redemption Count / (Sales Count + 1)` is a descriptive ratio, not a capacity measure.

High-activity and low-activity intervals in the app are defined using the 90th and 20th percentiles of the filtered activity distribution. These are statistical screening thresholds, not proof of congestion or idle vessel capacity.

## Important limitations
The supplied dataset specification does not include vessel capacity, trip-level passenger loads, actual departure schedules, vessel assignment, staffing, operating cost, queue length, or unique passenger identifiers. Therefore, actual vessel capacity utilization, over-capacity, idle vessel capacity, cost inefficiency, and safety risk cannot be directly quantified from ticket counts alone. These require additional operational data.

## Dashboard screenshot notes
The provided Power BI screenshots show four report pages. Some displayed KPI totals differ between pages (for example, total activity appears as approximately 25.76M on one page, approximately 9.54M on another, and approximately 26M on the seasonal page). Before publishing final results, reconcile each page's filters, measure definitions, date coverage, and aggregation logic.

## Suggested repository structure
```text
ferry-operational-analytics/
├── app.py
├── requirements.txt
├── README.md
├── research_paper.pdf
├── executive_summary.pdf
├── project_video_script.txt
├── dashboard_screenshots/
└── ferry_cleaned_data.csv   # only if redistribution is permitted
```
