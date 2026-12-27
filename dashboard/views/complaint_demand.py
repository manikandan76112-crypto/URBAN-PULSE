# UrbanPulse - Complaint Demand

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components import (
    display_bar_chart,
    render_chart,
    render_insight
)

from src.dashboard_queries import calculate_hourly_exposure


def render(load_selected_chart, start_date, end_date):

    # Retrieve filtered complaint and agency data

    try:

        complaint_df = load_selected_chart(
            "complaint_volume"
        )

        agency_df = load_selected_chart(
            "agency_volume"
        )

    except Exception:

        st.error(
            "Unable to retrieve complaint demand data."
        )

        return

    # Display category and agency rankings side by side

    complaint_col, agency_col = st.columns(2)

    with complaint_col:

        if not complaint_df.empty:

            display_bar_chart(
                complaint_df,
                "complaint_type",
                "Top 10 Complaint Categories",
                "#2DD4BF"
            )

            top_complaint = complaint_df.iloc[0]

            st.caption(
                f"Leading category: "
                f"{top_complaint['complaint_type']} "
                f"({int(top_complaint['requests']):,} requests)."
            )

        else:

            st.info(
                "No complaint categories are available."
            )

    with agency_col:

        if not agency_df.empty:

            display_bar_chart(
                agency_df,
                "agency",
                "Top 10 Agencies by Workload",
                "#5084A5"
            )

            top_agency = agency_df.iloc[0]

            st.caption(
                f"Leading agency: "
                f"{top_agency['agency']} "
                f"({int(top_agency['requests']):,} requests)."
            )

        else:

            st.info(
                "No agency workload data is available."
            )

    st.caption(
        "Agency workload measures sampled complaint volume, "
        "not agency efficiency."
    )

    st.divider()

    # Weekday and hourly complaint demand

    st.subheader("Peak Complaint Periods")

    # Retrieve complaint counts and sampling exposure

    try:

        hourly_df = load_selected_chart(
            "weekday_hour_volume"
        )

        exposure_df = calculate_hourly_exposure(
            start_date,
            end_date
        )

    except Exception:

        st.warning(
            "Unable to calculate hourly demand. "
            "Please check the database connection "
            "and sampling metadata file."
        )

        return

    # Handle unavailable sampling exposure

    if exposure_df.empty:

        st.info(
            "No sampled time intervals are available "
            "for the selected date range."
        )

        return

    # Define weekday and hour ordering

    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    hour_order = list(range(24))

    # Create complaint count matrix

    complaint_matrix = hourly_df.pivot_table(
        index="created_weekday",
        columns="created_hour",
        values="requests",
        aggfunc="sum",
        fill_value=0
    ).reindex(
        index=weekday_order,
        columns=hour_order,
        fill_value=0
    )

    # Create sampling exposure matrix

    exposure_matrix = pd.crosstab(
        exposure_df["weekday"],
        exposure_df["hour"]
    ).reindex(
        index=weekday_order,
        columns=hour_order,
        fill_value=0
    )

    # Preserve exposure-adjusted demand calculation

    demand_matrix = complaint_matrix.div(
        exposure_matrix.where(
            exposure_matrix > 0
        )
    )

    # Create interactive heatmap

    heatmap_fig = px.imshow(
        demand_matrix,
        aspect="auto",
        color_continuous_scale="YlOrRd",
        labels={
            "x": "Hour of Day",
            "y": "Weekday",
            "color": "Complaints per sampled hour"
        },
        title="Exposure-Adjusted Complaint Demand"
    )

    heatmap_fig.update_xaxes(
        tickmode="linear",
        dtick=1
    )

    heatmap_fig.update_traces(
        hoverongaps=False,
        hovertemplate=(
            "Weekday: %{y}<br>"
            "Hour: %{x}:00<br>"
            "Complaints per sampled hour: "
            "%{z:.2f}<extra></extra>"
        )
    )

    # Display heatmap

    render_chart(
        heatmap_fig,
        height=380,
        key="complaint_demand_heatmap"
    )

    # Identify the highest observed demand period

    valid_demand = demand_matrix.stack().dropna()

    if not valid_demand.empty:

        peak_value = float(valid_demand.max())

        if peak_value > 0:

            peak_day, peak_hour = valid_demand.idxmax()

            render_insight(
                "Peak sampled demand",
                f"An observed peak occurs on **{peak_day} "
                f"at {int(peak_hour):02d}:00**, with "
                f"**{peak_value:,.2f} complaints per sampled "
                f"hour**. This pattern can support further "
                f"staffing and scheduling investigation."
            )

    # Sampling methodology and limitations

    st.caption(
        f"Sampled hours in selected date range: "
        f"{len(exposure_df):,}. "
        "Blank cells indicate unsampled time periods, "
        "not zero complaint demand."
    )

    st.caption(
        "The heatmap represents sampled complaint intensity, "
        "not the complete annual NYC complaint reporting rate."
    )