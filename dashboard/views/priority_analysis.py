# Step 8.6.5.5 - Priority Analysis page


from math import log10
from decimal import Decimal, ROUND_HALF_UP

import plotly.express as px
import streamlit as st

from dashboard.components import render_chart, render_insight


def render(load_selected_chart, kpis):

    # Step 1 - Priority Analysis page heading


    st.caption(
        "Rule-based prioritization combining complaint "
        "volume and median resolution duration."
    )


    # Step 2 - Retrieve dynamically classified complaint data

    try:

        priority_df = load_selected_chart(
            "priority_analysis"
        )

    except Exception:

        st.error(
            "Unable to retrieve priority analysis data."
        )

        return


    # Step 3 - Handle insufficient eligible records

    if priority_df.empty:

        st.info(
            "No complaint categories have at least "
            "100 valid resolution durations for "
            "the selected filters."
        )

        return


    priority_df = priority_df.copy()


    # Step 4 - Retrieve dynamic high-volume threshold

    high_volume_threshold = float(
        priority_df["high_volume_threshold"].iloc[0]
    )


    # Step 5 - Identify high-priority complaint categories

    high_priority_df = priority_df[
        priority_df["is_high_priority"] == 1
    ].copy()


    # Step 6 - Calculate priority summary metrics

    high_priority_requests = int(
        high_priority_df["total_requests"].sum()
    )

    total_requests = int(
        kpis["total_requests"]
    )

    if total_requests > 0:

        priority_share = (
            Decimal(high_priority_requests)
            * 100
            / Decimal(total_requests)
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        priority_share_display = f"{priority_share}%"

    else:

        priority_share_display = "N/A"


    # Step 7 - Display priority KPIs

    pcol1, pcol2, pcol3, pcol4 = st.columns(4)

    pcol1.metric(
        "Eligible Categories",
        f"{len(priority_df):,}"
    )

    pcol2.metric(
        "High-Priority Categories",
        f"{len(high_priority_df):,}"
    )

    pcol3.metric(
        "High-Priority Requests",
        f"{high_priority_requests:,}"
    )

    pcol4.metric(
        "Share of Filtered Requests",
        priority_share_display
    )

    with st.expander("How priority is determined"):

        st.caption(
            f"Current high-volume threshold: "
            f"{high_volume_threshold:,.2f} requests."
        )

        st.markdown(
            "A category is eligible with at least 100 valid "
            "resolution durations. It is high priority only if "
            "its total request volume is at or above the calculated "
            "third-quartile (Q3) volume threshold **and** its median "
            "recorded resolution exceeds 72 hours."
        )

        st.caption(
            "This rule identifies categories for further investigation. "
            "It is not an official severity or emergency rating."
        )

    st.divider()


    # Step 8 - Priority classification labels

    priority_df["priority_label"] = (
        priority_df["is_high_priority"].map({
            1: "High Priority",
            0: "Other Eligible Categories"
        })
    )


    # Step 9 - Logarithmic transformation
    # Preserve zero-hour median resolution values

    priority_df["median_log"] = (
        priority_df["median_hours"].map(
            lambda hours: log10(1 + hours)
        )
    )


    # Step 10 - Visualize complaint priority matrix
    

    priority_fig = px.scatter(

        priority_df,

        x="total_requests",
        y="median_log",

        color="priority_label",

        hover_name="complaint_type",

        hover_data={
            "total_requests": ":,",
            "valid_durations": ":,",
            "median_hours": ":.2f",
            "median_days": ":.2f",
            "median_log": False
        },

        log_x=True,

        color_discrete_map={
            "High Priority": "#dc2626",
            "Other Eligible Categories": "#5084a5"
        },

        labels={
            "total_requests": "Total Requests",
            "median_log": "Median Resolution (Hours)",
            "priority_label": "Classification"
        },

        title="Complaint Volume vs Median Resolution Duration"
    )


    # Step 11 - Display original hour values
    # on the transformed resolution axis

    hour_ticks = [
        0, 1, 10, 72, 100, 1000, 10000
    ]

    priority_fig.update_yaxes(
        tickvals=[
            log10(1 + h) for h in hour_ticks
        ],
        ticktext=[
            str(h) for h in hour_ticks
        ]
    )


    # Draw dynamic high-volume threshold

    priority_fig.add_vline(
        x=high_volume_threshold,
        line_dash="dash",
        line_color="gray"
    )


    # Draw slow-resolution threshold

    priority_fig.add_hline(
        y=log10(1 + 72),
        line_dash="dash",
        line_color="gray"
    )


    # Configure scatter plot appearance

    priority_fig.update_traces(
        marker=dict(size=10)
    )

    render_chart(
        priority_fig,
        height=540,
        key="priority_scatter_chart"
    )

    st.caption(
        "Red markers identify high-priority categories. "
        "Dashed lines represent the selected complaint "
        "volume and resolution thresholds."
    )

    st.caption(
        "Both axes use logarithmic transformations. "
        "The vertical transformation preserves "
        "zero-hour median durations."
    )


    # Step 12 - Display high-priority complaint categories
    # Business Question: Which complaint categories
    # require further operational investigation?

    st.divider()

    st.subheader("High-Priority Complaint Categories")

    if high_priority_df.empty:

        st.info(
            "No eligible categories meet both priority "
            "conditions for the selected filters. This does "
            "not mean there are no complaints or service problems."
        )

    else:

        priority_bar = px.bar(

            high_priority_df,

            x="total_requests",
            y="complaint_type",

            orientation="h",

            color="median_days",

            text="total_requests",

            color_continuous_scale="YlOrRd",

            hover_data={
                "valid_durations": ":,",
                "median_hours": ":.2f",
                "median_days": ":.2f"
            },

            labels={
                "complaint_type": "Complaint Category",
                "total_requests": "Sampled Requests",
                "median_days": "Median Resolution Days"
            },

            title="High-Priority Complaint Categories"
        )

        priority_bar.update_yaxes(
            autorange="reversed"
        )

        priority_bar.update_traces(
            texttemplate="%{text:,}"
        )

        # Align the existing bar chart and details table
        ranking_col, table_col = st.columns([3, 2])

        chart_height = max(
            320,
            min(560, 55 * len(high_priority_df) + 130)
        )

        with ranking_col:

            render_chart(
                priority_bar,
                height=chart_height,
                key="priority_category_bar"
            )

        with table_col:

            with st.container(border=True):

                st.markdown("**Priority category details**")

                st.dataframe(
                    high_priority_df[[
                        "complaint_type",
                        "total_requests",
                        "valid_durations",
                        "median_hours",
                        "median_days"
                    ]].round(2),
                    width="stretch",
                    hide_index=True,
                    height=max(240, chart_height - 70),
                    column_config={
                        "complaint_type": "Category",
                        "total_requests": "Requests",
                        "valid_durations": "Valid durations",
                        "median_hours": st.column_config.NumberColumn(
                            "Median (hrs)", format="%.2f"
                        ),
                        "median_days": st.column_config.NumberColumn(
                            "Median (days)", format="%.2f"
                        )
                    }
                )

        # Dynamic insight using the existing classified categories
        leading_category = high_priority_df.iloc[0]

        render_insight(
            "Where to investigate first",
            f"**{leading_category['complaint_type']}** has the "
            f"highest sampled request volume among the classified "
            f"high-priority categories "
            f"({int(leading_category['total_requests']):,} requests). "
            f"Altogether, {len(high_priority_df):,} categories meet "
            f"both thresholds and account for "
            f"**{priority_share_display}** of selected requests. "
            f"Review their workload and resolution processes "
            f"before deciding on any operational changes."
        )


    # Step 13 - Analytical limitations

    st.caption(
        "Priority classification is based on analytical "
        "thresholds, not official emergency severity "
        "or service-level agreements."
    )

    st.caption(
        "The complaint volume threshold is recalculated "
        "for the selected filters. Priority classifications "
        "may therefore change between filtered populations."
    )