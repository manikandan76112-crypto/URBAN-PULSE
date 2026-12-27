# Step 8.6.4 - Reusable dashboard UI components
# Purpose: Centralize visualization, statistical presentation
# and metric formatting functions

import pandas as pd
import plotly.express as px
import streamlit as st

# Shared chart presentation
# Preserve each chart's data, axis ranges, ranking and existing height.

def render_chart(fig, height=None, key=None):

    fig.update_layout(
        paper_bgcolor="#0B1120",
        plot_bgcolor="#0B1120",
        font=dict(color="#F1F5F9", size=13),
        title_font=dict(color="#F1F5F9", size=16),
        margin=dict(l=18, r=22, t=58, b=22),
        hoverlabel=dict(
            bgcolor="#1E293B",
            bordercolor="#334155",
            font_color="#F1F5F9"
        )
    )

    fig.update_xaxes(
        automargin=True,
        gridcolor="#334155",
        zerolinecolor="#334155"
    )

    fig.update_yaxes(
        automargin=True,
        gridcolor="#334155",
        zerolinecolor="#334155"
    )

    if height is not None:
        fig.update_layout(height=height)

    st.plotly_chart(
        fig,
        width="stretch",
        key=key
    )


# Shared business insight card
# Page modules supply their own filter-aware interpretation.

def render_insight(title, message):

    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.write(message)


# Step 8.4.5.3 - Format nullable KPI values

def format_kpi(value, suffix=""):

    if value is None:
        return "N/A"

    return f"{value:,.2f}{suffix}"

    # Step 8.4.6.8 - Create reusable horizontal bar chart

def display_bar_chart(
    data,
    category,
    title,
    color
):

    fig = px.bar(
        data,
        x="requests",
        y=category,
        orientation="h",
        text="requests",
        title=title,
        labels={
            "requests": "Sampled Complaint Requests",
            category: category.replace("_", " ").title()
        }
    )

    fig.update_traces(
        marker_color=color,
        texttemplate="%{text:,}"
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    fig.update_layout(height=500)

    render_chart(fig)


# Step 8.4.7.7 - Show complaint status counts and shares

def display_status_distribution(data):

    st.caption(
        "Status is the recorded administrative label. Recorded closure is "
        "defined separately using the presence of a closure date."
    )

    if data.empty:
        st.info("No complaint statuses are available for these filters.")
        return

    data = data.assign(percentage=100 * data["requests"] / data["requests"].sum())
    scale = st.radio("Request count scale", ["Linear", "Logarithmic"], horizontal=True)

    fig = px.bar(
        data, x="status", y="requests", text="requests",
        log_y=scale == "Logarithmic",
        hover_data={"percentage": ":.2f"},
        labels={"status": "Recorded status", "requests": "Requests",
                "percentage": "Share of requests (%)"},
        title="Sampled Requests by Recorded Status"
    )
    fig.update_traces(marker_color="#168a7c", texttemplate="%{text:,}")
    fig.update_layout(height=380)
    render_chart(fig)
    with st.expander("View complaint status data"):
        st.dataframe(
            data, hide_index=True, width="stretch",
            column_config={
                "status": "Recorded status",
                "requests": st.column_config.NumberColumn("Requests", format="%d"),
                "percentage": st.column_config.NumberColumn("Share (%)", format="%.2f")
            }
        )


# Step 8.4.7.8 - Visualize the SQL rankings with their sample sizes

def display_resolution_ranking(data, category, title, value, color, minimum_message, table_label):

    st.caption(minimum_message)

    if data.empty:
        st.info(f"{title}. No groups meet the minimum sample-size requirement for these filters.")
        return

    labels = {
        "agency": "Agency", "complaint_type": "Complaint category",
        "total_requests": "Total requests", "recorded_closed": "Recorded closures",
        "no_recorded_closure": "Without recorded closure",
        "closure_rate_pct": "Recorded closure (%)", "valid_durations": "Valid durations",
        "median_hours": "Median duration (hours)", "median_days": "Median duration (days)"
    }
    hover_data = {
        column: ":.2f" if column in ("median_hours", "median_days", "closure_rate_pct") else ":,d"
        for column in data.columns if column not in (category, value)
    }
    hover_data[value] = ":,.2f"

    fig = px.bar(
        data, x=value, y=category, orientation="h", text=value,
        labels=labels, hover_data=hover_data, title=title
    )
    fig.update_traces(marker_color=color, texttemplate="%{text:,.2f}")
    fig.update_yaxes(autorange="reversed", categoryorder="array", categoryarray=data[category].tolist())
    fig.update_layout(height=max(300, 32 * len(data) + 100))
    if value == "closure_rate_pct":
        fig.update_xaxes(range=[0, 100], ticksuffix="%")
    render_chart(fig)

    with st.expander(table_label):
        st.dataframe(
            data, hide_index=True, width="stretch",
            column_config={
                column: st.column_config.NumberColumn(
                    labels[column], format="%.2f" if column in (
                        "median_hours", "median_days", "closure_rate_pct"
                    ) else "%d"
                ) if column != category else labels[column]
                for column in data.columns
            }
        )


# Step 8.4.7.9 - Calculate distribution statistics from valid durations

def calculate_resolution_statistics(durations):

    if durations.empty:
        return None

    q1, q3, p95 = durations.quantile([0.25, 0.75, 0.95])
    iqr = q3 - q1
    lower_fence, upper_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = int(((durations < lower_fence) | (durations > upper_fence)).sum())

    return {
        "mean": durations.mean(), "median": durations.median(),
        "std": durations.std(), "q1": q1, "q3": q3, "iqr": iqr,
        "skewness": durations.skew(), "kurtosis": durations.kurt(),
        "p95": p95, "outliers": outliers,
        "outlier_pct": 100 * outliers / len(durations)
    }


# Step 8.4.7.10 - Visualize the full and zoomed duration distributions

def display_resolution_distribution(data):

    durations = data["resolution_hours"].dropna().astype(float)
    stats = calculate_resolution_statistics(durations)

    if stats is None:
        st.info("No valid resolution durations are available for these filters.")
        return

    statistic_labels = {
        "mean": "Mean (hours)", "median": "Median (hours)",
        "std": "Sample standard deviation (hours)", "q1": "Q1 (hours)",
        "q3": "Q3 (hours)", "iqr": "IQR (hours)",
        "skewness": "Skewness", "kurtosis": "Excess kurtosis"
    }
    statistics_table = pd.DataFrame({
        "Statistic": list(statistic_labels.values()),
        "Value": [f"{stats[key]:,.2f}" if pd.notna(stats[key]) else "N/A"
                  for key in statistic_labels]
    })
    col1, col2, col3 = st.columns(3)
    col1.metric("Valid durations", f"{len(durations):,}")
    col2.metric("IQR outliers", f"{stats['outliers']:,} ({stats['outlier_pct']:.2f}%)")
    col3.metric("95th percentile", f"{stats['p95']:,.2f} hrs")
    st.caption(
        "Outliers fall below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR. "
        "All valid durations contribute to the statistics. Sample standard deviation, "
        "skewness and excess kurtosis are unavailable when the sample is too small."
    )

    view = st.radio("Distribution view", ["Full distribution", "Zoomed to 95th percentile"], horizontal=True)
    zoomed = view == "Zoomed to 95th percentile"
    # Re-bin the visible data to reveal its shape while retaining the full-sample box plot.
    visible = durations[durations <= stats["p95"]] if zoomed else durations

    histogram = px.histogram(
        visible.to_frame(name="resolution_hours"), x="resolution_hours", nbins=50,
        labels={"resolution_hours": "Resolution duration (hours)"},
        title="Resolution Duration Histogram"
    )
    histogram.update_traces(marker_color="#168a7c")
    histogram.update_yaxes(title="Valid durations")

    box = px.box(
        durations.to_frame(name="resolution_hours"), x="resolution_hours", points="outliers",
        labels={"resolution_hours": "Resolution duration (hours)"},
        title="Resolution Duration Box Plot"
    )
    box.update_traces(marker_color="#5084a5", quartilemethod="linear")
    if zoomed:
        upper_limit = max(float(stats["p95"]), 0.01)
        histogram.update_traces(xbins=dict(start=0, end=upper_limit, size=upper_limit / 50))
        histogram.update_xaxes(range=[0, upper_limit])
        box.update_xaxes(range=[0, upper_limit])
        st.caption(
            f"Zoom displays {len(visible):,} durations at or below P95. "
            f"{len(durations) - len(visible):,} longer durations are outside the zoom. "
            "Box-plot quartiles and outlier calculations use all valid durations."
        )
    histogram.update_layout(height=340)
    box.update_layout(height=340)

    histogram_col, box_col = st.columns(2)
    with histogram_col:
        render_chart(histogram)
    with box_col:
        render_chart(box)

    with st.expander("View descriptive statistics"):
        st.dataframe(statistics_table, hide_index=True, width="stretch")


# Step 8.4.7.11 - Compare durations against the illustrative 72-hour benchmark

def display_prolonged_resolution(data):

    st.caption(
        "72 hours is an illustrative analytical benchmark, not an official service-level agreement. "
        "Shares use valid recorded resolution durations; requests with missing durations are excluded."
    )
    durations = data["resolution_hours"].dropna()
    if durations.empty:
        st.info("No valid resolution durations are available for this comparison.")
        return

    prolonged_count = int((durations > 72).sum())
    comparison = pd.DataFrame({
        "duration_band": ["Within 72 hours (≤72)", "Exceeding 72 hours (>72)"],
        "requests": [len(durations) - prolonged_count, prolonged_count]
    })
    comparison["percentage"] = 100 * comparison["requests"] / len(durations)

    fig = px.bar(
        comparison, x="duration_band", y="requests", color="duration_band",
        text="percentage", hover_data={"percentage": ":.2f"},
        labels={"duration_band": "Duration band", "requests": "Valid durations",
                "percentage": "Share (%)"},
        color_discrete_sequence=["#168a7c", "#5084a5"],
        title="Valid Durations Within and Exceeding 72 Hours"
    )
    fig.update_traces(texttemplate="%{text:.2f}%")
    fig.update_layout(showlegend=False, height=380)
    render_chart(fig)
    with st.expander("View 72-hour duration comparison data"):
        st.dataframe(
            comparison, hide_index=True, width="stretch",
            column_config={"duration_band": "Duration band", "requests": "Valid durations",
                           "percentage": st.column_config.NumberColumn("Share (%)", format="%.2f")}
        )