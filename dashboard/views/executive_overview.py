# UrbanPulse - Executive Overview

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components import render_chart, render_insight


def render(load_selected_chart, start_date, end_date):

    # Retrieve existing filtered analytical results

    monthly_df = load_selected_chart("monthly_volume").copy()

    borough_df = load_selected_chart("borough_volume")

    complaint_df = load_selected_chart("complaint_volume")

    # Prepare monthly complaint trends

    monthly_df["month"] = pd.to_datetime({
        "year": monthly_df["created_year"],
        "month": monthly_df["created_month"],
        "day": 1
    })

    month_index = pd.period_range(
        start=start_date,
        end=end_date,
        freq="M"
    ).to_timestamp()

    monthly_df = (
        monthly_df
        .set_index("month")["requests"]
        .reindex(month_index, fill_value=0)
        .rename_axis("month")
        .reset_index()
    )

    total_requests = int(monthly_df["requests"].sum())

    # Monthly complaint chart

    monthly_fig = px.line(
        monthly_df,
        x="month",
        y="requests",
        markers=True,
        title="Monthly Complaint Volume",
        labels={
            "month": "Month",
            "requests": "Sampled Requests"
        }
    )

    monthly_fig.update_traces(
        line_color="#2DD4BF",
        line_width=3,
        marker_size=7,
        hovertemplate=(
            "%{x|%B %Y}<br>"
            "Requests: %{y:,}<extra></extra>"
        )
    )

    monthly_fig.update_xaxes(
        tickformat="%b %Y"
    )

    # Generate filter-aware business insights

    insights = []

    if total_requests > 0:

        if not complaint_df.empty:

            top_complaint = complaint_df.iloc[0]

            complaint_name = top_complaint["complaint_type"]

            complaint_count = int(top_complaint["requests"])

            complaint_share = (
                complaint_count / total_requests * 100
            )

            insights.append(
                f"**{complaint_name}** is the leading "
                f"complaint category, accounting for "
                f"{complaint_share:.2f}% of selected requests."
            )

        if not monthly_df.empty:

            peak_month = monthly_df.loc[
                monthly_df["requests"].idxmax()
            ]

            month_name = peak_month["month"].strftime("%B %Y")

            peak_count = int(peak_month["requests"])

            insights.append(
                f"**{month_name}** has the highest sampled "
                f"monthly volume with {peak_count:,} requests."
            )

        if not borough_df.empty:

            top_borough = borough_df.iloc[0]

            borough_name = top_borough["borough"]

            borough_count = int(top_borough["requests"])

            borough_share = (
                borough_count / total_requests * 100
            )

            insights.append(
                f"**{borough_name}** is the leading recorded "
                f"borough group with {borough_share:.2f}% "
                f"of selected requests."
            )

    # Navigate to resolution analysis

    def explore_resolution():

        st.session_state["selected_page"] = (
            "Resolution Performance"
        )

    # Monthly trend and business insights

    trend_col, insight_col = st.columns([3, 2])

    with trend_col:

        render_chart(
            monthly_fig,
            height=340,
            key="executive_monthly_trend"
        )

        st.caption(
            "Monthly counts represent sampled complaints, "
            "not complete citywide monthly totals."
        )

    with insight_col:

        render_insight(
            "What stands out",
            "\n\n".join(insights)
            if insights
            else "No insights are available for these filters."
        )

        st.button(
            "Explore Resolution Performance",
            type="primary",
            on_click=explore_resolution,
            key="executive_resolution_button"
        )

    # Borough complaint volume

    if not borough_df.empty:

        borough_fig = px.bar(
            borough_df,
            x="requests",
            y="borough",
            orientation="h",
            text="requests",
            title="Complaint Volume by Borough",
            labels={
                "borough": "Borough",
                "requests": "Sampled Requests"
            }
        )

        borough_fig.update_traces(
            marker_color="#168A7C",
            texttemplate="%{text:,}",
            hovertemplate=(
                "%{y}<br>"
                "Requests: %{x:,}<extra></extra>"
            )
        )

        borough_fig.update_yaxes(
            autorange="reversed"
        )

        render_chart(
            borough_fig,
            height=330,
            key="executive_borough_volume"
        )

        st.caption(
            "Complaint counts are not adjusted for borough "
            "population or reporting behaviour."
        )

    else:

        st.info(
            "No borough data is available for these filters."
        )