# UrbanPulse - Main dashboard application controller

import sys
from pathlib import Path

import streamlit as st


# Configure project module search path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT))


# Configure dashboard page

st.set_page_config(
    page_title="UrbanPulse | NYC 311 Analytics",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Import centralized data access functions

from src.dashboard_queries import (
    get_filtered_kpis,
    get_chart_data
)

from dashboard.filters import render_filters
from dashboard.components import format_kpi


# Import analytical pages

from dashboard.views.executive_overview import (
    render as render_executive_overview
)

from dashboard.views.complaint_demand import (
    render as render_complaint_demand
)

from dashboard.views.resolution_performance import (
    render as render_resolution_performance
)

from dashboard.views.geographic_intelligence import (
    render as render_geographic_intelligence
)

from dashboard.views.priority_analysis import (
    render as render_priority_analysis
)

from dashboard.views.record_explorer import (
    render as render_record_explorer
)


# Load dashboard stylesheet

def load_styles():

    css_file = (
        PROJECT_ROOT
        / "dashboard"
        / "assets"
        / "style.css"
    )

    if css_file.exists():

        css = css_file.read_text(encoding="utf-8")

        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True
        )


# Render sidebar navigation

def render_navigation():

    with st.sidebar:

        st.markdown(
            """
            <h1 style="font-size: 2.2rem; font-weight: 800;">
                Urban<span style="color: #2DD4BF;">Pulse</span>
            </h1>
            """,
            unsafe_allow_html=True
        )

        st.caption("NYC 311 Intelligence")

        st.divider()

        selected_page = st.radio(
            "Navigation",
            options=[
                "Executive Overview",
                "Complaint Demand",
                "Resolution Performance",
                "Geographic Intelligence",
                "Priority Analysis",
                "Record Explorer"
            ],
            key="selected_page",
            label_visibility="collapsed"
        )

        st.divider()

        

    return selected_page


# Display shared KPI metrics

def render_shared_kpis(kpis):

    st.subheader("Filtered Complaint Overview")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Total Requests",
        f"{kpis['total_requests']:,}"
    )

    col2.metric(
        "Recorded Closure Rate",
        format_kpi(kpis["closure_rate_pct"], "%")
    )

    col3.metric(
        "No Recorded Closure",
        f"{kpis['no_recorded_closure']:,}"
    )

    col4.metric(
        "Median Resolution",
        format_kpi(kpis["median_hours"], " hrs")
    )

    col5.metric(
        "Over 72 Hours",
        format_kpi(kpis["over_72_pct"], "%")
    )

    st.caption(
        f"Valid resolution durations: "
        f"{kpis['valid_durations']:,} | "
        f"Durations exceeding 72 hours: "
        f"{kpis['over_72_count']:,}"
    )

    st.caption(
        "Closure is defined by recorded closure date. "
        "The 72-hour threshold is an illustrative benchmark, "
        "not an official service-level agreement."
    )


# Main application

def main():

    load_styles()

    # Render navigation before filters to preserve page selection

    selected_page = render_navigation()

    # Display selected page heading

    st.title(selected_page)

    st.caption(
        "NYC 311 Citizen Complaint Intelligence "
        "& Resolution Analytics | 2025 Sample"
    )

    # Initialize global dashboard filters

    (
        start_date,
        end_date,
        selected_boroughs,
        selected_types
    ) = render_filters()

    st.divider()

    # Retrieve filtered business KPIs

    try:

        kpis = get_filtered_kpis(
            start_date,
            end_date,
            selected_boroughs,
            selected_types
        )

    except Exception:

        st.error(
            "Unable to retrieve filtered KPI results. "
            "Please check the database connection."
        )

        st.stop()

    # Display shared KPI metrics

    render_shared_kpis(kpis)

    # Handle empty filtered results

    if kpis["total_requests"] == 0:

        st.warning(
            "No sampled complaints match your selected filters. "
            "Try expanding the date range, changing the borough "
            "or complaint category, or using Reset Filters."
        )

        st.stop()

    st.divider()

    # Filter-aware chart retrieval

    def load_selected_chart(analysis_name):

        return get_chart_data(
            analysis_name,
            start_date,
            end_date,
            selected_boroughs,
            selected_types
        )

    # Route to selected analytical page

    if selected_page == "Executive Overview":

        render_executive_overview(
            load_selected_chart,
            start_date,
            end_date
        )

    elif selected_page == "Complaint Demand":

        render_complaint_demand(
            load_selected_chart,
            start_date,
            end_date
        )

    elif selected_page == "Resolution Performance":

        render_resolution_performance(
            load_selected_chart,
            kpis
        )

    elif selected_page == "Geographic Intelligence":

        render_geographic_intelligence(
            load_selected_chart
        )

    elif selected_page == "Priority Analysis":

        render_priority_analysis(
            load_selected_chart,
            kpis
        )

    elif selected_page == "Record Explorer":

        render_record_explorer(
            start_date,
            end_date,
            selected_boroughs,
            selected_types,
            kpis
        )


# Application entry point

if __name__ == "__main__":

    main()