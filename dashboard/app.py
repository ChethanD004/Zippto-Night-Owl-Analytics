
import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path

# ============================================================
# ZIPPTO NIGHT OWL - INTERACTIVE ANALYTICS DASHBOARD
# ============================================================

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
ORDERS_FILE = BASE_DIR / "dashboard_orders.csv.gz"
STORE_FILE = BASE_DIR / "dashboard_store_nights.csv.gz"

NIGHT_BAND = "00:00-03:59 Night"

# ------------------------------------------------------------
# CITY STANDARDISATION
# ------------------------------------------------------------

CITY_MAPPING = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}


def standardise_city(value):
    if pd.isna(value):
        return "Unknown"

    cleaned = str(value).strip().lower()
    return CITY_MAPPING.get(cleaned, cleaned.title())


# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------

@st.cache_data
def load_data():

    orders = pd.read_csv(ORDERS_FILE, compression="gzip")
    stores = pd.read_csv(STORE_FILE, compression="gzip")

    required_columns = [
        "order_id", "customer_id", "city", "created_at_ist",
        "order_date", "order_week", "hour_band",
        "experiment_group", "gmv", "net_revenue",
        "contribution_before_store_cost"
    ]

    missing = [c for c in required_columns if c not in orders.columns]

    if missing:
        raise ValueError(f"Missing columns in dashboard orders: {missing}")

    orders["city"] = orders["city"].apply(standardise_city)
    stores["city"] = stores["city"].apply(standardise_city)

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"], errors="coerce"
    )

    orders["order_date"] = pd.to_datetime(
        orders["order_date"], errors="coerce"
    )

    stores["order_date"] = pd.to_datetime(
        stores["order_date"], errors="coerce"
    )

    numeric_columns = [
        "gmv", "discount", "delivery_fee", "net_revenue",
        "contribution_before_store_cost",
        "allocated_night_store_cost",
        "promised_minutes", "delivered_minutes"
    ]

    for column in numeric_columns:
        if column in orders.columns:
            orders[column] = pd.to_numeric(
                orders[column], errors="coerce"
            )

    stores["night_store_cost"] = pd.to_numeric(
        stores["night_store_cost"], errors="coerce"
    ).fillna(0)

    for column in ["hour_band", "order_week", "experiment_group"]:
        orders[column] = (
            orders[column].fillna("Unknown").astype(str).str.strip()
        )

    orders["order_id"] = orders["order_id"].astype(str)

    return orders, stores


try:
    orders, store_nights = load_data()

except Exception as error:
    st.error(f"Data loading error: {error}")
    st.stop()


# ------------------------------------------------------------
# HEADER
# ------------------------------------------------------------

st.title("🌙 ZIPPTO NIGHT OWL")
st.subheader("Night Delivery Analytics Dashboard")

st.write(
    "Monitor business performance, delivery operations, "
    "unit economics and experiment performance."
)

st.divider()


# ------------------------------------------------------------
# SIDEBAR FILTERS
# ------------------------------------------------------------

st.sidebar.title("🎛️ Dashboard Controls")
st.sidebar.write("Choose one option from each dropdown.")

cities = sorted(orders["city"].dropna().unique().tolist())
hours = sorted(orders["hour_band"].dropna().unique().tolist())
weeks = sorted(orders["order_week"].dropna().unique().tolist())
groups = sorted(orders["experiment_group"].dropna().unique().tolist())

city_options = ["All Cities"] + cities
hour_options = ["All Hours"] + hours
week_options = ["All Weeks"] + weeks
group_options = ["All Groups"] + groups


def reset_filters():
    st.session_state["city_select"] = "All Cities"
    st.session_state["hour_select"] = "All Hours"
    st.session_state["week_select"] = "All Weeks"
    st.session_state["group_select"] = "All Groups"


selected_city = st.sidebar.selectbox(
    "📍 Select City",
    city_options,
    key="city_select"
)

selected_hour = st.sidebar.selectbox(
    "🕒 Select Hour Band",
    hour_options,
    key="hour_select"
)

selected_week = st.sidebar.selectbox(
    "📅 Select Week",
    week_options,
    key="week_select"
)

selected_group = st.sidebar.selectbox(
    "🧪 Select Experiment Group",
    group_options,
    key="group_select"
)

st.sidebar.divider()

st.sidebar.button(
    "🔄 Reset All Filters",
    on_click=reset_filters,
    use_container_width=True
)

st.sidebar.divider()

st.sidebar.caption("All dashboard sections update automatically.")


# ------------------------------------------------------------
# APPLY ALL FILTERS
# ------------------------------------------------------------

filtered = orders.copy()

if selected_city != "All Cities":
    filtered = filtered[
        filtered["city"] == selected_city
    ].copy()

if selected_hour != "All Hours":
    filtered = filtered[
        filtered["hour_band"] == selected_hour
    ].copy()

if selected_week != "All Weeks":
    filtered = filtered[
        filtered["order_week"] == selected_week
    ].copy()

if selected_group != "All Groups":
    filtered = filtered[
        filtered["experiment_group"] == selected_group
    ].copy()


st.info(
    f"Showing {filtered['order_id'].nunique():,} orders "
    f"based on your selections."
)


# ------------------------------------------------------------
# CITY DATA VALIDATION
# ------------------------------------------------------------

with st.expander("Check city-wise data availability"):

    city_check = (
        orders.groupby("city")
        .agg(
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique")
        )
        .reset_index()
    )

    st.dataframe(
        city_check,
        use_container_width=True,
        hide_index=True
    )


# ------------------------------------------------------------
# STORE COST CALCULATION
# ------------------------------------------------------------

store_filter = store_nights.copy()

if selected_city != "All Cities":
    store_filter = store_filter[
        store_filter["city"] == selected_city
    ]

if selected_week != "All Weeks":
    store_week = (
        store_filter["order_date"]
        .dt.to_period("W")
        .astype(str)
    )

    store_filter = store_filter[
        store_week == selected_week
    ]

night_selected = (
    selected_hour == "All Hours"
    or selected_hour == NIGHT_BAND
)

total_store_cost = (
    store_filter["night_store_cost"].sum()
    if night_selected else 0
)


# ------------------------------------------------------------
# KPI CALCULATIONS
# ------------------------------------------------------------

total_orders = filtered["order_id"].nunique()
total_gmv = filtered["gmv"].sum()
total_revenue = filtered["net_revenue"].sum()

aov = total_gmv / total_orders if total_orders else 0

total_customers = filtered["customer_id"].nunique()

customer_counts = (
    filtered.groupby("customer_id")["order_id"].nunique()
)

repeat_customers = (customer_counts > 1).sum()

repeat_rate = (
    repeat_customers / total_customers * 100
    if total_customers else 0
)

on_time_rate = 0

if {"promised_minutes", "delivered_minutes"}.issubset(filtered.columns):

    valid = filtered.dropna(
        subset=["promised_minutes", "delivered_minutes"]
    )

    if not valid.empty:
        on_time_rate = (
            (valid["delivered_minutes"] <= valid["promised_minutes"]).mean()
            * 100
        )

contribution_before_store = (
    filtered["contribution_before_store_cost"].sum()
)

if selected_group == "All Groups":
    total_contribution = contribution_before_store - total_store_cost

    contribution_per_order = (
        total_contribution / total_orders if total_orders else 0
    )
else:
    total_contribution = None
    contribution_per_order = None


# ------------------------------------------------------------
# KPI DISPLAY
# ------------------------------------------------------------

st.header("📊 Business Performance Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Orders", f"{total_orders:,}")
c2.metric("Total GMV", f"₹{total_gmv:,.0f}")
c3.metric("Average Order Value", f"₹{aov:,.2f}")
c4.metric("Net Revenue", f"₹{total_revenue:,.0f}")

c5, c6, c7, c8 = st.columns(4)

c5.metric("Total Customers", f"{total_customers:,}")
c6.metric("Repeat Customer Rate", f"{repeat_rate:.2f}%")
c7.metric("On-Time Delivery", f"{on_time_rate:.2f}%")

if contribution_per_order is not None:
    c8.metric(
        "Contribution / Order",
        f"₹{contribution_per_order:,.2f}"
    )
else:
    c8.metric("Contribution / Order", "N/A")

st.metric(
    "Contribution Before Store Cost",
    f"₹{contribution_before_store:,.2f}"
)

if total_contribution is not None:
    st.metric(
        "Total Contribution After Store Cost",
        f"₹{total_contribution:,.2f}"
    )
else:
    st.warning(
        "Select All Groups to see contribution after shared store costs."
    )

st.metric("Night Store Cost", f"₹{total_store_cost:,.2f}")

st.divider()


# ------------------------------------------------------------
# CITY PERFORMANCE
# ------------------------------------------------------------

st.header("1. City-wise Performance")

if not filtered.empty:

    city_summary = (
        filtered.groupby("city")
        .agg(
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            GMV=("gmv", "sum"),
            net_revenue=("net_revenue", "sum")
        )
        .reset_index()
    )

    city_summary["AOV"] = (
        city_summary["GMV"] / city_summary["orders"]
    )

    st.dataframe(
        city_summary.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.bar_chart(
        city_summary.set_index("city")["orders"]
    )

else:
    city_summary = pd.DataFrame()
    st.warning("No city data available for these filters.")

st.divider()


# ------------------------------------------------------------
# HOUR BAND PERFORMANCE
# ------------------------------------------------------------

st.header("2. Hour Band Performance")

if not filtered.empty:

    hour_summary = (
        filtered.groupby("hour_band")
        .agg(
            orders=("order_id", "nunique"),
            GMV=("gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            contribution=(
                "contribution_before_store_cost", "sum"
            )
        )
        .reset_index()
    )

    hour_summary["AOV"] = (
        hour_summary["GMV"] / hour_summary["orders"]
    )

    st.dataframe(
        hour_summary.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.bar_chart(
        hour_summary.set_index("hour_band")["orders"]
    )

else:
    st.info("No hour-band data available.")

st.divider()


# ------------------------------------------------------------
# WEEKLY PERFORMANCE
# ------------------------------------------------------------

st.header("3. Weekly Trends")

if not filtered.empty:

    weekly_summary = (
        filtered.groupby("order_week")
        .agg(
            orders=("order_id", "nunique"),
            GMV=("gmv", "sum"),
            revenue=("net_revenue", "sum")
        )
        .reset_index()
        .sort_values("order_week")
    )

    st.line_chart(
        weekly_summary.set_index("order_week")[["orders", "GMV"]]
    )

    st.dataframe(
        weekly_summary.round(2),
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No weekly data available.")

st.divider()


# ------------------------------------------------------------
# EXPERIMENT PERFORMANCE
# ------------------------------------------------------------

st.header("4. Experiment Group Comparison")

if not filtered.empty:

    experiment_summary = (
        filtered.groupby("experiment_group")
        .agg(
            orders=("order_id", "nunique"),
            customers=("customer_id", "nunique"),
            GMV=("gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            contribution_before_store=(
                "contribution_before_store_cost", "sum"
            ),
            average_delivery_fee=("delivery_fee", "mean")
        )
        .reset_index()
    )

    experiment_summary["AOV"] = (
        experiment_summary["GMV"] / experiment_summary["orders"]
    )

    experiment_summary["Orders per Customer"] = (
        experiment_summary["orders"] / experiment_summary["customers"]
    )

    st.dataframe(
        experiment_summary.round(2),
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No experiment data available.")

st.divider()


# ------------------------------------------------------------
# ORDER SEARCH
# ------------------------------------------------------------

st.header("5. Order-level Drill-down")

search_order = st.text_input(
    "🔎 Search Order ID",
    placeholder="Example: O0000129"
)

drill = filtered.copy()

if search_order.strip():
    drill = drill[
        drill["order_id"].str.contains(
            search_order.strip(),
            case=False,
            na=False
        )
    ]

drill_columns = [
    "order_id",
    "customer_id",
    "city",
    "created_at_ist",
    "hour_band",
    "gmv",
    "discount",
    "delivery_fee",
    "net_revenue",
    "contribution_before_store_cost",
    "experiment_group"
]

available_columns = [
    c for c in drill_columns if c in drill.columns
]

st.write(f"Matching orders: {len(drill):,}")

st.dataframe(
    drill[available_columns].sort_values(
        "created_at_ist",
        ascending=False
    ),
    use_container_width=True,
    hide_index=True
)

st.divider()


# ------------------------------------------------------------
# DOWNLOAD REPORTS
# ------------------------------------------------------------

st.header("6. Download Reports")

download_col1, download_col2 = st.columns(2)

with download_col1:

    st.download_button(
        "⬇️ Download Filtered Orders",
        data=drill[available_columns].to_csv(index=False),
        file_name="zippto_filtered_orders.csv",
        mime="text/csv",
        use_container_width=True
    )

with download_col2:

    st.download_button(
        "⬇️ Download City Summary",
        data=city_summary.to_csv(index=False),
        file_name="zippto_city_summary.csv",
        mime="text/csv",
        use_container_width=True
    )


# ------------------------------------------------------------
# FOOTER
# ------------------------------------------------------------

st.divider()

st.caption(
    "ZIPPTO NIGHT OWL | INTERACTIVE BUSINESS ANALYTICS"
)

st.caption(
    "Source: cleaned delivered orders since launch."
)

st.success("Dashboard is running successfully!")
