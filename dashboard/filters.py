# UrbanPulse - Global dashboard filters
# Purpose: Manage horizontal filter widgets and session state.


import streamlit as st

from src.dashboard_queries import load_filter_options

def render_filters():

    # Retrieve available filter values

    try:
        min_date, max_date, boroughs, complaint_types = (
            load_filter_options()
        )

    except Exception:
        st.error(
            "Unable to retrieve filter options. "
            "Please check the database connection."
        )
        st.stop()

    if min_date is None or max_date is None:
        st.warning("No complaint records are available.")
        st.stop()

    # Reset all filters

    def reset_filters():
        st.session_state["dashboard_dates"] = (
            min_date, max_date
        )
        st.session_state["dashboard_boroughs"] = []
        st.session_state["dashboard_types"] = []

    

    # Horizontal filter layout

    col1, col2, col3 = st.columns([3, 2, 3])

    with col1:
        selected_dates = st.date_input(
            "Created date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key="dashboard_dates"
        )

    with col2:
        selected_boroughs = st.multiselect(
            "Borough",
            options=boroughs,
            default=[],
            placeholder="All boroughs",
            key="dashboard_boroughs"
        )

    with col3:
        selected_types = st.multiselect(
            "Complaint type",
            options=complaint_types,
            default=[],
            placeholder="All categories",
            key="dashboard_types"
        )

    # Quick filter buttons

    # Sidebar reset button


    st.sidebar.button(
        "Reset Filters",
         on_click=reset_filters,
         use_container_width=True
    )

    # Validate selected date range

    if len(selected_dates) != 2:
        st.info(
            "Please select both a start and an end date."
        )
        st.stop()

    start_date, end_date = selected_dates

    # Preserve the original return structure

    return (
        start_date,
        end_date,
        selected_boroughs,
        selected_types
    )