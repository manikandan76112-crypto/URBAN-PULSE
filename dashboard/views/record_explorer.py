# Step 8.6.5.6 - Complaint Record Explorer page
# Business Question: Which individual complaint records
# contribute to the selected analytical results?

import pandas as pd
import streamlit as st

from src.dashboard_queries import get_filtered_records


def render(
    start_date,
    end_date,
    selected_boroughs,
    selected_types,
    kpis
):

    # Step 1 - Record Explorer page heading


    st.caption(
        "Explore individual sampled complaint records "
        "using the selected global dashboard filters."
    )


    # Step 2 - Retrieve total filtered record count

    total_records = int(
        kpis["total_requests"]
    )

    if total_records == 0:

        st.info(
            "No complaint records match "
            "the selected filters."
        )

        return


    # Step 3 - Configure pagination controls

    control_col1, control_col2, column_col = st.columns([1, 1, 3])

    with control_col1:

        page_size = st.selectbox(
            "Records per page",
            options=[25, 50, 100, 250],
            index=1,
            key="record_page_size"
        )


    # Calculate total available pages

    total_pages = (
        total_records + page_size - 1
    ) // page_size


    # Step 4 - Manage pagination state
    # Reset pagination when filters or page size change

    filter_signature = (
        start_date,
        end_date,
        tuple(sorted(selected_boroughs)),
        tuple(sorted(selected_types)),
        page_size
    )

    if (
        st.session_state.get("record_filter_signature")
        != filter_signature
    ):

        st.session_state["record_page_number"] = 1

        st.session_state["record_filter_signature"] = (
            filter_signature
        )


    # Ensure the stored page remains within valid boundaries

    current_page = st.session_state.get(
        "record_page_number",
        1
    )

    if current_page > total_pages or current_page < 1:

        st.session_state["record_page_number"] = 1


    # Step 5 - Create page-number selection

    with control_col2:

        if total_pages > 1:

            page_number = st.number_input(
                "Page number",
                min_value=1,
                max_value=total_pages,
                step=1,
                key="record_page_number"
            )

        else:

            page_number = 1

            st.caption("Page 1 of 1")


    # Step 6 - Calculate SQL pagination offset

    offset = (
        int(page_number) - 1
    ) * page_size


    # Step 7 - Retrieve selected records from MySQL

    try:

        records_df = get_filtered_records(
            start_date,
            end_date,
            selected_boroughs,
            selected_types,
            page_size,
            offset
        )

    except Exception:

        st.error(
            "Unable to retrieve filtered complaint records."
        )

        return


    # Step 8 - Handle empty record results

    if records_df.empty:

        st.info(
            "No complaint records are available "
            "on the selected page."
        )

        return


    # Step 9 - Display pagination summary

    first_record = offset + 1

    last_record = offset + len(records_df)

    st.caption(
        f"Showing records {first_record:,} "
        f"to {last_record:,} "
        f"of {total_records:,} matching requests | "
        f"Page {int(page_number):,} "
        f"of {total_pages:,}"
    )


    # Step 10 - Prepare user-friendly complaint data

    display_df = records_df.copy()


    # Convert recorded closure flags

    display_df["is_closed"] = (
        display_df["is_closed"]
        .map({1: "Yes", 0: "No"})
        .fillna("N/A")
    )


    # Convert prolonged resolution flags

    display_df["over_72_hours"] = (
        display_df["over_72_hours"]
        .map({1: "Yes", 0: "No"})
        .fillna("N/A")
    )


    # Format valid resolution durations

    display_df["resolution_hours"] = (
        pd.to_numeric(
            display_df["resolution_hours"],
            errors="coerce"
        ).round(2)
    )


    # Step 11 - Rename technical database columns

    display_df = display_df.rename(columns={

        "unique_key": "Complaint ID",

        "created_date": "Created Date",

        "closed_date": "Closed Date",

        "agency": "Agency",

        "complaint_type": "Complaint Category",

        "borough": "Borough",

        "status": "Recorded Status",

        "is_closed": "Recorded Closure",

        "resolution_hours": "Resolution Hours",

        "over_72_hours": "Over 72 Hours"
    })


    # Choose which returned columns to display.
    # An empty selection keeps all original columns.
    with column_col:

        selected_columns = st.multiselect(
            "Visible columns",
            options=display_df.columns.tolist(),
            default=[],
            placeholder="All columns",
            key="record_visible_columns"
        )

    visible_df = (
        display_df[selected_columns]
        if selected_columns
        else display_df
    )

    # Display filtered complaint records
    st.dataframe(
        visible_df,

        use_container_width=True,

        hide_index=True,

        height=500,

        column_config={

            "Complaint ID": st.column_config.TextColumn(
                "Complaint ID"
            ),

            "Created Date": st.column_config.DatetimeColumn(
                "Created Date",
                format="YYYY-MM-DD HH:mm:ss"
            ),

            "Closed Date": st.column_config.DatetimeColumn(
                "Closed Date",
                format="YYYY-MM-DD HH:mm:ss"
            ),

            "Resolution Hours": st.column_config.NumberColumn(
                "Resolution Hours",
                format="%.2f"
            )
        }
    )


    # Previous / next controls use the existing page-number state.
    # Callbacks run before the page-number widget is rendered.

    def move_page(direction):

        current = int(st.session_state.get("record_page_number", 1))

        st.session_state["record_page_number"] = max(
            1, min(total_pages, current + direction)
        )

    previous_col, next_col, page_col, export_col = st.columns(
        [1, 1, 2, 2]
    )

    with previous_col:

        st.button(
            "Previous",
            key="record_previous",
            on_click=move_page,
            args=(-1,),
            disabled=int(page_number) <= 1
        )

    with next_col:

        st.button(
            "Next",
            key="record_next",
            on_click=move_page,
            args=(1,),
            disabled=int(page_number) >= total_pages
        )

    with page_col:

        st.caption(
            f"Page {int(page_number):,} of {total_pages:,}"
        )

    with export_col:

        st.download_button(
            "Download this page (CSV)",
            data=visible_df.to_csv(index=False, na_rep=""),
            file_name=f"urbanpulse_records_page_{int(page_number)}.csv",
            mime="text/csv",
            key="record_download_page"
        )

    st.caption(
        "The CSV includes the displayed columns and current page only. "
        "Creation-date filters apply; closure dates may extend beyond 2025."
    )
