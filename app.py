import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import date

# ------------------------------------------------------------
# PAGE CONFIGURATION
# ------------------------------------------------------------
st.set_page_config(
    page_title="Toronto Ferry | Operational Analytics",
    page_icon="⛴️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.main {background-color: #f7f9fc;}
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {
    background: white; border: 1px solid #e5eaf2;
    padding: 14px 16px; border-radius: 12px;
}
div[data-testid="stTabs"] button {font-weight: 600;}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# PROJECT CONFIGURATION
# ------------------------------------------------------------
RAW_CSV_URL = "https://raw.githubusercontent.com/sayeednawaz/Ferry-Capacity-Utilization-and-Operational-Efficiency-Analytics-System./main/Toronto%20Island%20Ferry%20Tickets.csv"

st.title("⛴️ Ferry Capacity Utilization & Operational Efficiency Analytics")
st.caption("Toronto Island Ferry Ticket Activity | Historical Analysis | 2015–2025")

# ------------------------------------------------------------
# DATA LOADING
# ------------------------------------------------------------
@st.cache_data(show_spinner="Loading ferry ticket dataset...")
def load_from_github(url):
    return pd.read_csv(url)

@st.cache_data(show_spinner=False)
def load_uploaded_file(file):
    return pd.read_csv(file)

def normalize_columns(frame):
    frame = frame.copy()
    frame.columns = [str(c).strip() for c in frame.columns]
    return frame

def find_column(columns, candidates):
    normalized = {str(c).lower().replace("_", " ").strip(): c for c in columns}
    for candidate in candidates:
        key = candidate.lower().replace("_", " ").strip()
        if key in normalized:
            return normalized[key]
    return None

with st.sidebar:
    st.header("⚙️ Data & Filters")
    data_source = st.radio("Choose data source", ["GitHub dataset (default)", "Upload CSV"])
    uploaded = None
    if data_source == "Upload CSV":
        uploaded = st.file_uploader("Upload ferry ticket CSV", type=["csv"])

try:
    if data_source == "Upload CSV":
        if uploaded is None:
            st.info("Please upload your CSV file from the sidebar.")
            st.stop()
        raw = load_uploaded_file(uploaded)
    else:
        raw = load_from_github(RAW_CSV_URL)
    raw = normalize_columns(raw)
except Exception as exc:
    st.error("Dataset could not be loaded automatically.")
    st.error(f"Technical detail: {exc}")
    st.info("Check that the GitHub repository and CSV are public, or choose Upload CSV in the sidebar.")
    st.stop()

timestamp_col = find_column(raw.columns, ["Timestamp", "DateTime", "Date Time", "Date"])
sales_col = find_column(raw.columns, ["Sales Count", "Sales", "Ticket Sales"])
redemption_col = find_column(raw.columns, ["Redemption Count", "Redemptions", "Redemption"])

if not all([timestamp_col, sales_col, redemption_col]):
    st.error("Required columns were not detected.")
    st.write("Columns found in file:", list(raw.columns))
    st.stop()

# ------------------------------------------------------------
# DATA VALIDATION / PREPARATION
# ------------------------------------------------------------
df = raw.copy()
df[timestamp_col] = pd.to_datetime(df[timestamp_col], errors="coerce")
df[sales_col] = pd.to_numeric(df[sales_col], errors="coerce")
df[redemption_col] = pd.to_numeric(df[redemption_col], errors="coerce")

rows_original = len(df)
missing_timestamp = int(df[timestamp_col].isna().sum())
missing_sales = int(df[sales_col].isna().sum())
missing_redemption = int(df[redemption_col].isna().sum())
negative_rows = int(((df[sales_col] < 0) | (df[redemption_col] < 0)).fillna(False).sum())

df = df.dropna(subset=[timestamp_col, sales_col, redemption_col]).copy()
df = df[(df[sales_col] >= 0) & (df[redemption_col] >= 0)].copy()
df = df.sort_values(timestamp_col)

if df.empty:
    st.error("No valid records remain after validation.")
    st.stop()

df["Total Activity"] = df[sales_col] + df[redemption_col]
df["Redemption Pressure Ratio"] = df[redemption_col] / (df[sales_col] + 1)
df["Date"] = df[timestamp_col].dt.date
df["Year"] = df[timestamp_col].dt.year
df["Month"] = df[timestamp_col].dt.month
df["Month Name"] = df[timestamp_col].dt.month_name()
df["Hour"] = df[timestamp_col].dt.hour
df["Day Name"] = df[timestamp_col].dt.day_name()
df["Day Number"] = df[timestamp_col].dt.dayofweek
df["Weekday Type"] = np.where(df["Day Number"] >= 5, "Weekend", "Weekday")
df["Season"] = df[timestamp_col].dt.month.map({
    12:"Winter", 1:"Winter", 2:"Winter",
    3:"Spring", 4:"Spring", 5:"Spring",
    6:"Summer", 7:"Summer", 8:"Summer",
    9:"Autumn", 10:"Autumn", 11:"Autumn"
})

# ------------------------------------------------------------
# SIDEBAR FILTERS
# ------------------------------------------------------------
with st.sidebar:
    st.divider()
    min_date = df[timestamp_col].min().date()
    max_date = df[timestamp_col].max().date()
    selected_dates = st.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    years = sorted(df["Year"].dropna().unique().tolist())
    selected_years = st.multiselect("Year", years, default=years)
    season_options = ["Winter", "Spring", "Summer", "Autumn"]
    selected_seasons = st.multiselect("Season", season_options, default=season_options)
    day_options = ["Weekday", "Weekend"]
    selected_days = st.multiselect("Day type", day_options, default=day_options)
    granularity = st.selectbox("Timeline granularity", ["15-minute", "Hourly", "Daily"], index=1)
    st.caption(f"Source rows: {rows_original:,}")

if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date, end_date = min_date, max_date

filtered = df[
    (df[timestamp_col].dt.date >= start_date) &
    (df[timestamp_col].dt.date <= end_date) &
    (df["Year"].isin(selected_years)) &
    (df["Season"].isin(selected_seasons)) &
    (df["Weekday Type"].isin(selected_days))
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Change the filters in the sidebar.")
    st.stop()

# ------------------------------------------------------------
# KPI CALCULATIONS
# ------------------------------------------------------------
total_sales = filtered[sales_col].sum()
total_redemptions = filtered[redemption_col].sum()
total_activity = filtered["Total Activity"].sum()
avg_activity = filtered["Total Activity"].mean()
peak_activity = filtered["Total Activity"].max()
min_activity = filtered["Total Activity"].min()
idle_threshold = filtered["Total Activity"].quantile(0.20)
high_threshold = filtered["Total Activity"].quantile(0.90)
low_share = (filtered["Total Activity"] <= idle_threshold).mean() * 100
high_share = (filtered["Total Activity"] >= high_threshold).mean() * 100
avg_pressure = filtered["Redemption Pressure Ratio"].mean()

# ------------------------------------------------------------
# TOP LEVEL SUMMARY
# ------------------------------------------------------------
st.subheader("Executive Overview")
st.markdown("A filtered overview of ferry ticket activity. Values represent ticket events, not verified unique passengers or vessel occupancy.")

k1,k2,k3,k4 = st.columns(4)
k1.metric("Total Sales", f"{total_sales:,.0f}")
k2.metric("Total Redemptions", f"{total_redemptions:,.0f}")
k3.metric("Combined Activity", f"{total_activity:,.0f}")
k4.metric("Average Interval Activity", f"{avg_activity:,.2f}")

k5,k6,k7,k8 = st.columns(4)
k5.metric("Peak Interval Activity", f"{peak_activity:,.0f}")
k6.metric("Minimum Interval Activity", f"{min_activity:,.0f}")
k7.metric("Low-Activity Intervals", f"{low_share:.1f}%")
k8.metric("High-Activity Intervals", f"{high_share:.1f}%")

st.divider()

# ------------------------------------------------------------
# TABS / MODULES
# ------------------------------------------------------------
tab_overview, tab_time, tab_congestion, tab_season, tab_quality, tab_data = st.tabs([
    "📊 Operational Overview",
    "🕒 Time Analysis",
    "🌡️ Activity Pressure",
    "🍂 Seasonal & Historical",
    "✅ Data Validation",
    "📋 Data Explorer"
])

# ----- TAB 1: OPERATIONAL OVERVIEW -----
with tab_overview:
    left, right = st.columns(2)
    with left:
        sales_redemption = pd.DataFrame({
            "Metric": ["Sales", "Redemptions"],
            "Count": [total_sales, total_redemptions]
        })
        st.plotly_chart(
            px.bar(sales_redemption, x="Metric", y="Count", color="Metric",
                   title="Ticket Sales vs Redemptions", text_auto=",.0f"),
            use_container_width=True
        )
    with right:
        weekday_summary = filtered.groupby("Weekday Type", as_index=False)["Total Activity"].mean()
        st.plotly_chart(
            px.bar(weekday_summary, x="Weekday Type", y="Total Activity",
                   title="Average Interval Activity: Weekday vs Weekend",
                   text_auto=".2s"),
            use_container_width=True
        )

    daily = filtered.groupby("Date", as_index=False)["Total Activity"].sum()
    st.plotly_chart(
        px.line(daily, x="Date", y="Total Activity",
                title="Daily Combined Ticket Activity"),
        use_container_width=True
    )

# ----- TAB 2: TIME ANALYSIS -----
with tab_time:
    freq = {"15-minute": "15min", "Hourly": "h", "Daily": "D"}[granularity]
    timeline = (filtered.set_index(timestamp_col)
                .resample(freq)[[sales_col, redemption_col, "Total Activity"]]
                .sum(min_count=1).dropna().reset_index())
    st.subheader(f"{granularity} Activity Timeline")
    st.plotly_chart(
        px.line(timeline, x=timestamp_col, y="Total Activity",
                title=f"Combined Activity by {granularity}"),
        use_container_width=True
    )
    hourly = filtered.groupby("Hour", as_index=False)["Total Activity"].mean()
    st.plotly_chart(
        px.bar(hourly, x="Hour", y="Total Activity",
               title="Average Activity by Hour", text_auto=".2s"),
        use_container_width=True
    )
    day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    daily_week = filtered.groupby("Day Name", as_index=False)["Total Activity"].mean()
    daily_week["Day Name"] = pd.Categorical(daily_week["Day Name"], categories=day_order, ordered=True)
    daily_week = daily_week.sort_values("Day Name")
    st.plotly_chart(
        px.bar(daily_week, x="Day Name", y="Total Activity",
               title="Average Activity by Day of Week"),
        use_container_width=True
    )

# ----- TAB 3: ACTIVITY PRESSURE -----
with tab_congestion:
    st.subheader("High-Activity and Low-Activity Screening")
    st.caption("Thresholds are calculated from the currently filtered data: top 10% and bottom 20%. They are descriptive flags, not confirmed congestion or idle vessel capacity.")
    filtered["Activity Status"] = np.select(
        [filtered["Total Activity"] >= high_threshold,
         filtered["Total Activity"] <= idle_threshold],
        ["High activity", "Low activity"],
        default="Middle activity"
    )
    status_counts = filtered["Activity Status"].value_counts().rename_axis("Status").reset_index(name="Intervals")
    p1,p2 = st.columns(2)
    with p1:
        st.plotly_chart(
            px.pie(status_counts, names="Status", values="Intervals",
                   title="Distribution of Activity Bands", hole=0.45),
            use_container_width=True
        )
    with p2:
        st.plotly_chart(
            px.histogram(filtered, x="Total Activity", nbins=50,
                         title="Distribution of Interval Activity"),
            use_container_width=True
        )

    heat = filtered.pivot_table(index="Day Name", columns="Hour",
                                values="Total Activity", aggfunc="mean")
    heat = heat.reindex(day_order)
    st.plotly_chart(
        px.imshow(heat, aspect="auto", color_continuous_scale="Blues",
                  labels=dict(x="Hour", y="Day", color="Avg activity"),
                  title="Average Activity Heatmap: Day vs Hour"),
        use_container_width=True
    )

    st.markdown("#### Highest activity intervals")
    st.dataframe(
        filtered.nlargest(15, "Total Activity")[[timestamp_col, sales_col, redemption_col, "Total Activity"]],
        use_container_width=True
    )
    st.markdown("#### Lowest activity intervals")
    st.dataframe(
        filtered.nsmallest(15, "Total Activity")[[timestamp_col, sales_col, redemption_col, "Total Activity"]],
        use_container_width=True
    )

# ----- TAB 4: SEASONAL / HISTORICAL -----
with tab_season:
    season_summary = filtered.groupby("Season", as_index=False).agg(
        Total_Activity=("Total Activity", "sum"),
        Average_Interval_Activity=("Total Activity", "mean"),
        Record_Count=("Total Activity", "count")
    )
    season_order = ["Winter", "Spring", "Summer", "Autumn"]
    season_summary["Season"] = pd.Categorical(season_summary["Season"], categories=season_order, ordered=True)
    season_summary = season_summary.sort_values("Season")

    st.plotly_chart(
        px.bar(season_summary, x="Season", y="Total_Activity",
               title="Total Activity by Season", text_auto=",.0f"),
        use_container_width=True
    )
    st.plotly_chart(
        px.bar(season_summary, x="Season", y="Average_Interval_Activity",
               title="Average Interval Activity by Season"),
        use_container_width=True
    )

    yearly = filtered.groupby("Year", as_index=False)["Total Activity"].sum().sort_values("Year")
    if len(yearly) > 1:
        yearly["YoY Change %"] = yearly["Total Activity"].pct_change() * 100
    st.plotly_chart(
        px.line(yearly, x="Year", y="Total Activity", markers=True,
                title="Historical Annual Activity Trend"),
        use_container_width=True
    )
    monthly = filtered.groupby(["Month", "Month Name"], as_index=False)["Total Activity"].mean().sort_values("Month")
    st.plotly_chart(
        px.bar(monthly, x="Month Name", y="Total Activity",
               title="Average Activity by Month"),
        use_container_width=True
    )
    st.dataframe(season_summary, use_container_width=True)
    if len(yearly) > 1:
        st.dataframe(yearly, use_container_width=True)

# ----- TAB 5: DATA QUALITY -----
with tab_quality:
    st.subheader("Data Quality Summary")
    q1,q2,q3,q4 = st.columns(4)
    q1.metric("Original rows", f"{rows_original:,}")
    q2.metric("Valid rows", f"{len(df):,}")
    q3.metric("Missing timestamps", f"{missing_timestamp:,}")
    q4.metric("Negative-count rows", f"{negative_rows:,}")

    quality_table = pd.DataFrame({
        "Validation Check": [
            "Original row count",
            "Missing / invalid timestamps",
            "Missing / invalid sales values",
            "Missing / invalid redemption values",
            "Rows with negative ticket counts",
            "Rows retained after validation"
        ],
        "Result": [
            rows_original, missing_timestamp, missing_sales,
            missing_redemption, negative_rows, len(df)
        ]
    })
    st.dataframe(quality_table, use_container_width=True)

    gaps = df[timestamp_col].sort_values().diff().value_counts().head(15)
    if not gaps.empty:
        st.markdown("#### Most common timestamp gaps")
        st.dataframe(gaps.rename_axis("Time Gap").reset_index(name="Occurrences"),
                     use_container_width=True)

    st.markdown("#### Numeric summary")
    st.dataframe(df[[sales_col, redemption_col, "Total Activity",
                     "Redemption Pressure Ratio"]].describe().T,
                 use_container_width=True)

# ----- TAB 6: DATA EXPLORER -----
with tab_data:
    st.subheader("Filtered Records")
    st.write(f"Showing {len(filtered):,} records after applying filters.")
    st.dataframe(filtered, use_container_width=True, height=450)
    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download filtered data as CSV",
        data=csv_bytes,
        file_name="ferry_filtered_analysis.csv",
        mime="text/csv"
    )

# ------------------------------------------------------------
# INSIGHTS / RECOMMENDATIONS
# ------------------------------------------------------------
st.divider()
st.subheader("💡 Operational Interpretation")
st.markdown("""
- **High-activity periods:** Review these intervals against actual vessel loads, trip schedules, queue information, and staffing before making deployment decisions.
- **Low-activity periods:** Compare these intervals with vessel schedules and operating costs to assess whether resource adjustments are justified.
- **Seasonal patterns:** Use multi-year comparisons to inform seasonal planning, while considering weather, holidays, and service disruptions.
- **Next data requirement:** Add vessel capacity, trip-level passenger counts, vessel assignment, staffing, and operating-cost data to calculate true capacity and cost-efficiency measures.
""")

st.warning(
    "Important limitation: Sales Count + Redemption Count is a combined ticket-event activity indicator. "
    "It is not necessarily a unique passenger count. Without vessel capacity and trip-level passenger-load data, "
    "this application cannot calculate actual vessel occupancy, prove overcrowding, or measure idle vessel capacity."
)

st.caption("Developed for the Ferry Capacity Utilization & Operational Efficiency Analytics project.")
