# Step 8.6.5.3 - Resolution Performance page

import streamlit as st

from dashboard.components import (
    display_status_distribution,
    display_resolution_ranking,
    display_resolution_distribution,
    display_prolonged_resolution,
    render_insight,
    format_kpi
)


def render(load_selected_chart, kpis):

    # Step 1 - Resolution performance page heading


    st.caption(
        "Analyze recorded complaint closure, resolution "
        "efficiency and statistical duration patterns."
    )


    # Step 2 - Retrieve filtered resolution data

    try:

        status_df = load_selected_chart(
            "status_distribution"
        )

        closure_df = load_selected_chart(
            "agency_closure"
        )

        complaint_median_df = load_selected_chart(
            "complaint_median"
        )

        agency_median_df = load_selected_chart(
            "agency_median"
        )

        duration_df = load_selected_chart(
            "resolution_durations"
        )

    except Exception:

        st.error(
            "Unable to retrieve resolution performance data. "
            "Please check the database connection."
        )

        return


    # Step 3 - Organize analytical sections into tabs

    closure_tab, efficiency_tab, distribution_tab = st.tabs([
        "Closure Performance",
        "Resolution Efficiency",
        "Statistical Distribution"
    ])


    # Step 4 - Closure Performance

    with closure_tab:

        st.caption(
            f"Recorded closures: "
            f"{kpis['recorded_closed']:,} | "
            f"Without recorded closure: "
            f"{kpis['no_recorded_closure']:,}"
        )

        status_col, closure_col = st.columns(2)


        # Complaint status distribution

        with status_col:

            display_status_distribution(
                status_df
            )


        # Agency recorded closure rates

        with closure_col:

            display_resolution_ranking(
                closure_df,
                "agency",
                "10 Lowest Agency Recorded Closure Rates",
                "closure_rate_pct",
                "#5084a5",
                "Minimum 100 total requests per agency. "
                "Rates use recorded closure dates.",
                "View agency closure data"
            )


        # Filter-aware closure insight
        if not closure_df.empty:

            lowest_agency = closure_df.iloc[0]

            render_insight(
                "Closure performance insight",
                f"**{lowest_agency['agency']}** has the lowest "
                f"recorded closure rate among eligible agencies "
                f"({lowest_agency['closure_rate_pct']:.2f}%). "
                f"Overall, {kpis['no_recorded_closure']:,} selected "
                f"requests have no recorded closure. Further review "
                f"should consider case complexity and request age."
            )

        # Analytical limitations

        st.caption(
            "Recorded closure does not independently confirm "
            "successful service delivery. Agency comparisons "
            "depend on case mix and the time available "
            "for requests to close."
        )


    # Step 5 - Resolution Efficiency

    with efficiency_tab:

        display_resolution_ranking(
            complaint_median_df,
            "complaint_type",
            "10 Complaint Categories with Longest Median Durations",
            "median_hours",
            "#168a7c",
            "Minimum 100 valid resolution durations "
            "per complaint category.",
            "View complaint category duration data"
        )


        agency_col, benchmark_col = st.columns(2)


        # Agency median resolution duration

        with agency_col:

            display_resolution_ranking(
                agency_median_df,
                "agency",
                "10 Longest Agency Median Durations",
                "median_hours",
                "#5084a5",
                "Minimum 100 valid resolution durations "
                "per agency.",
                "View agency duration data"
            )


        # Prolonged resolution benchmark analysis

        with benchmark_col:

            display_prolonged_resolution(
                duration_df
            )


        # Analytical limitations

        # Filter-aware resolution insights
        insights = []

        if not complaint_median_df.empty:

            longest_category = complaint_median_df.iloc[0]

            insights.append(
                f"**{longest_category['complaint_type']}** has the "
                f"longest median recorded resolution duration among "
                f"eligible categories "
                f"({longest_category['median_hours']:,.2f} hours)."
            )

        if not agency_median_df.empty:

            longest_agency = agency_median_df.iloc[0]

            insights.append(
                f"**{longest_agency['agency']}** has the longest "
                f"median recorded resolution duration among eligible agencies."
            )

        if kpis["valid_durations"] > 0:

            insights.append(
                f"**{format_kpi(kpis['over_72_pct'], '%')}** of valid "
                f"resolution durations exceed the illustrative 72-hour benchmark."
            )

        if insights:

            render_insight(
                "Resolution efficiency insights",
                "\n\n".join(insights)
            )

        st.caption(
            "Duration medians use non-missing, validated "
            "resolution hours. Requests without a valid "
            "duration are excluded from the median."
        )

        st.caption(
            "Rankings can be affected by incomplete closure "
            "records, ongoing requests and differences "
            "in case complexity. Median days = hours ÷ 24."
        )


    # Step 6 - Statistical Distribution
    

    with distribution_tab:

        display_resolution_distribution(
            duration_df
        )


        if kpis["valid_durations"] > 0:

            render_insight(
                "Understanding resolution duration",
                f"The selected records have a median resolution "
                f"duration of **{format_kpi(kpis['median_hours'], ' hours')}**. "
                f"Investigate the histogram, box plot and descriptive "
                f"statistics together to understand the spread "
                f"and longer-duration cases."
            )

    # Step 7 - Dataset interpretation

    st.caption(
        "All results describe the selected sampled "
        "2025 complaint requests, using their creation dates."
    )