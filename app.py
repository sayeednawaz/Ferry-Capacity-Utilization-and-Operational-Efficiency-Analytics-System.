import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="Toronto Ferry Operational Analytics", page_icon="⛴️", layout="wide")

st.title("Ferry Capacity Utilization & Operational Efficiency Analytics")
st.caption("Toronto Island Ferry ticket activity analysis | 2015–2025 project scope")

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload ticket activity CSV", type=["csv"])
    granularity = st.selectbox("Time granularity", ["15-minute", "Hourly", "Daily"])
    season_filter = st.multiselect("Season filter", ["Winter", "Spring", "Summer", "Autumn"],
                                  default=["Winter", "Spring", "Summer", "Autumn"])

if uploaded is None:
    st.info("Upload your cleaned CSV file to explore the dashboard. Expected fields: Timestamp, Sales Count, Redemption Count.")
    st.markdown("""
    **Expected data structure**
    - `Timestamp`: end time of a 15-minute interval
    - `Sales Count`: tickets sold in the interval
    - `Redemption Count`: tickets redeemed in the interval

    The app accepts common capitalization variants. It does not assume vessel capacity.
    """)
    st.stop()

df = pd.read_csv(uploaded)
df.columns = [str(c).strip() for c in df.columns]

def find_col(options):
    lookup = {c.lower().replace("_", " ").strip(): c for c in df.columns}
    for option in options:
        key = option.lower().replace("_", " ").strip()
        if key in lookup:
            return lookup[key]
    return None

time_col = find_col(["Timestamp", "DateTime", "Date Time", "Date"])
sales_col = find_col(["Sales Count", "Sales"])
redeem_col = find_col(["Redemption Count", "Redemptions", "Redemption"])

if not all([time_col, sales_col, redeem_col]):
    st.error("Required columns not found. Please include Timestamp, Sales Count, and Redemption Count.")
    st.write("Detected columns:", list(df.columns))
    st.stop()

df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
for c in [sales_col, redeem_col]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.dropna(subset=[time_col, sales_col, redeem_col]).copy()
df = df[(df[sales_col] >= 0) & (df[redeem_col] >= 0)].copy()

if df.empty:
    st.error("No valid rows remain after date and numeric validation.")
    st.stop()

df["Total Activity"] = df[sales_col] + df[redeem_col]
df["Date"] = df[time_col].dt.date
df["Hour"] = df[time_col].dt.hour
df["Day Name"] = df[time_col].dt.day_name()
df["Year"] = df[time_col].dt.year
df["Month"] = df[time_col].dt.month
df["Month Name"] = df[time_col].dt.month_name()
df["Weekday Type"] = np.where(df[time_col].dt.dayofweek >= 5, "Weekend", "Weekday")
df["Season"] = df[time_col].dt.month.map({
    12:"Winter", 1:"Winter", 2:"Winter",
    3:"Spring", 4:"Spring", 5:"Spring",
    6:"Summer", 7:"Summer", 8:"Summer",
    9:"Autumn", 10:"Autumn", 11:"Autumn"
})
df["Redemption Pressure Ratio"] = df[redeem_col] / (df[sales_col] + 1)

if granularity == "15-minute":
    freq = "15min"
elif granularity == "Hourly":
    freq = "h"
else:
    freq = "D"

agg = (df.set_index(time_col)
       .resample(freq)[[sales_col, redeem_col, "Total Activity"]]
       .sum(min_count=1).dropna().reset_index())

if season_filter:
    df = df[df["Season"].isin(season_filter)]

st.sidebar.metric("Valid records", f"{len(df):,}")
st.sidebar.metric("Date range", f"{df[time_col].min():%Y-%m-%d} to {df[time_col].max():%Y-%m-%d}")

total_sales = df[sales_col].sum()
total_redemptions = df[redeem_col].sum()
total_activity = df["Total Activity"].sum()
avg_interval = df["Total Activity"].mean()
peak = df["Total Activity"].max()
idle_threshold = df["Total Activity"].quantile(0.20)
idle_pct = (df["Total Activity"] <= idle_threshold).mean() * 100

c1,c2,c3,c4 = st.columns(4)
c1.metric("Total ticket sales", f"{total_sales:,.0f}")
c2.metric("Total redemptions", f"{total_redemptions:,.0f}")
c3.metric("Combined activity", f"{total_activity:,.0f}")
c4.metric("Average interval activity", f"{avg_interval:,.2f}")

st.caption("Combined activity is Sales Count + Redemption Count. It is an activity proxy, not a count of unique passengers or vessel occupancy.")

tab1, tab2, tab3, tab4 = st.tabs(["Activity Timeline", "Congestion & Idle Proxy", "Seasonal Analysis", "Data Quality"])

with tab1:
    st.subheader(f"Ticket activity by {granularity.lower()} interval")
    chart = px.line(agg, x=time_col, y=["Total Activity"], title="Combined ticket activity over time")
    st.plotly_chart(chart, use_container_width=True)
    st.subheader("Sales and redemption trend")
    long_df = agg.melt(id_vars=[time_col], value_vars=[sales_col, redeem_col],
                       var_name="Metric", value_name="Count")
    st.plotly_chart(px.line(long_df, x=time_col, y="Count", color="Metric"), use_container_width=True)

with tab2:
    st.subheader("Activity-pressure proxy")
    high_threshold = df["Total Activity"].quantile(0.90)
    df["Activity Band"] = np.select(
        [df["Total Activity"] >= high_threshold, df["Total Activity"] <= idle_threshold],
        ["High activity", "Low activity"], default="Middle activity")
    high_pct = (df["Activity Band"] == "High activity").mean() * 100
    a,b,c = st.columns(3)
    a.metric("High-activity intervals", f"{high_pct:.1f}%")
    b.metric("Low-activity intervals", f"{idle_pct:.1f}%")
    c.metric("Peak interval activity", f"{peak:,.0f}")
    st.plotly_chart(px.histogram(df, x="Total Activity", nbins=40, title="Distribution of interval activity"),
                    use_container_width=True)
    st.warning("High/low activity bands are statistical proxies. They do not prove crowding, safety risk, or unused vessel capacity.")

with tab3:
    st.subheader("Seasonal comparison")
    seasonal = df.groupby("Season", as_index=False)["Total Activity"].sum()
    order = ["Winter", "Spring", "Summer", "Autumn"]
    seasonal["Season"] = pd.Categorical(seasonal["Season"], categories=order, ordered=True)
    seasonal = seasonal.sort_values("Season")
    st.plotly_chart(px.bar(seasonal, x="Season", y="Total Activity", title="Combined activity by season"),
                    use_container_width=True)
    daily = df.groupby("Day Name", as_index=False)["Total Activity"].mean()
    day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    daily["Day Name"] = pd.Categorical(daily["Day Name"], categories=day_order, ordered=True)
    daily = daily.sort_values("Day Name")
    st.plotly_chart(px.bar(daily, x="Day Name", y="Total Activity", title="Average activity by day of week"),
                    use_container_width=True)

with tab4:
    st.subheader("Validation summary")
    interval_counts = df[time_col].sort_values().diff().value_counts().head(10)
    q1,q2,q3 = st.columns(3)
    q1.metric("Rows after validation", f"{len(df):,}")
    q2.metric("Negative count rows removed", "Not retained")
    q3.metric("Missing timestamps in retained data", f"{df[time_col].isna().sum():,}")
    st.write("Most common observed timestamp gaps:")
    st.dataframe(interval_counts.rename_axis("Gap").reset_index(name="Occurrences"), use_container_width=True)
    st.write("Descriptive statistics:")
    st.dataframe(df[[sales_col, redeem_col, "Total Activity"]].describe().T, use_container_width=True)

st.subheader("Interpretation and operational use")
st.markdown("""
- Use recurring high-activity time windows to review dispatch frequency and queue management.
- Use recurring low-activity windows to investigate whether schedules or staffing can be adjusted.
- Compare seasonal patterns before making seasonal deployment plans.
- Validate proposed changes with vessel-level capacity, trip logs, staffing, weather, and cost data.
""")
st.caption("This dashboard is decision support, not a real-time ferry dispatch or passenger-safety system.")
