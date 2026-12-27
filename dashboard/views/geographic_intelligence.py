# UrbanPulse - Geographic Intelligence

from math import log10

import plotly.express as px
import streamlit as st

from dashboard.components import (
    format_kpi,
    render_chart,
    render_insight
)


def render(load_selected_chart):

    # Retrieve existing filtered geographic data
    try:

        coverage_df = load_selected_chart("geographic_coverage")
        hotspot_df = load_selected_chart("geographic_hotspots")

    except Exception:

        st.error("Unable to retrieve geographic data.")
        return

    # Preserve geographic coverage calculations
    total_geo_requests = int(coverage_df["total_requests"].sum())
    valid_geo = int(coverage_df["valid_coordinates"].sum())
    invalid_geo = int(coverage_df["invalid_coordinates"].sum())

    coverage_pct = (
        100 * valid_geo / total_geo_requests
        if total_geo_requests > 0
        else None
    )

    geo_col1, geo_col2, geo_col3 = st.columns(3)

    geo_col1.metric("Valid Geographic Records", f"{valid_geo:,}")
    geo_col2.metric("Missing or Invalid Coordinates", f"{invalid_geo:,}")
    geo_col3.metric("Geographic Coverage", format_kpi(coverage_pct, "%"))

    st.divider()

    # Geographic concentration and hotspot rankings
    if hotspot_df.empty or valid_geo == 0:

        st.info(
            "No valid geographic records are available "
            "for the selected filters."
        )

    else:

        hotspot_df = hotspot_df.copy()

        # Existing 0.01-degree grid and log-count calculations
        hotspot_df["latitude_center"] = (
            hotspot_df["latitude_grid"] + 0.005
        )

        hotspot_df["longitude_center"] = (
            hotspot_df["longitude_grid"] + 0.005
        )

        hotspot_df["percentage"] = (
            100 * hotspot_df["total_requests"] / valid_geo
        )

        hotspot_df["log_requests"] = (
            hotspot_df["total_requests"].map(log10)
        )

        top_hotspots = hotspot_df.head(10).copy()

        top_hotspots["grid_location"] = (
            top_hotspots["latitude_grid"].map("{:.2f}".format)
            + ", "
            + top_hotspots["longitude_grid"].map("{:.2f}".format)
        )

        # Original full-width point map (no split columns)
        geo_fig = px.scatter_map(
            hotspot_df,
            lat="latitude_center",
            lon="longitude_center",
            size="total_requests",
            color="log_requests",
            size_max=25,
            opacity=0.85,
            color_continuous_scale="YlOrRd",
            range_color=(
                0,
                max(1.0, float(hotspot_df["log_requests"].max()))
            ),
            map_style="carto-darkmatter",
            center={"lat": 40.71, "lon": -73.95},
            zoom=9.5,
            hover_data={
                "latitude_grid": ":.2f",
                "longitude_grid": ":.2f",
                "total_requests": ":,",
                "percentage": ":.2f",
                "log_requests": False
            },
            labels={
                "total_requests": "Complaint Requests",
                "percentage": "Geographic Complaint Share (%)",
                "log_requests": "Log10 Complaint Count"
            },
            title="NYC 311 Geographic Complaint Concentration"
        )

        geo_fig.update_layout(
            height=650,
            margin=dict(l=0, r=0, t=50, b=0)
        )

        st.plotly_chart(
            geo_fig,
            width="stretch",
            key="geographic_concentration_chart"
        )

        st.caption(
            "Each marker represents a 0.01-degree geographic "
            "grid cell. Larger markers represent higher "
            "complaint counts. Color intensity uses a "
            "logarithmic transformation."
        )

        st.divider()
        st.subheader("Top 10 Geographic Hotspots")

        hotspot_col, details_col = st.columns([3, 2])

        with hotspot_col:

            # Preserve the ranking and raw count color scale
            hotspot_fig = px.bar(
                top_hotspots,
                x="total_requests",
                y="grid_location",
                orientation="h",
                text="total_requests",
                color="total_requests",
                color_continuous_scale="YlOrRd",
                labels={
                    "grid_location": "Latitude, Longitude",
                    "total_requests": "Sampled Requests"
                },
                title="Complaint Volume by Grid Cell"
            )

            hotspot_fig.update_yaxes(autorange="reversed")
            hotspot_fig.update_traces(texttemplate="%{text:,}")
            hotspot_fig.update_layout(coloraxis_showscale=False)

            render_chart(
                hotspot_fig,
                height=430,
                key="geographic_hotspot_ranking"
            )

        with details_col:

            with st.container(border=True):

                st.markdown("**Hotspot details**")

                st.dataframe(
                    top_hotspots[[
                        "latitude_grid",
                        "longitude_grid",
                        "total_requests",
                        "percentage"
                    ]].round(2),
                    width="stretch",
                    height=360,
                    hide_index=True,
                    column_config={
                        "latitude_grid": st.column_config.NumberColumn(
                            "Latitude", format="%.2f"
                        ),
                        "longitude_grid": st.column_config.NumberColumn(
                            "Longitude", format="%.2f"
                        ),
                        "total_requests": "Requests",
                        "percentage": st.column_config.NumberColumn(
                            "Share (%)", format="%.2f"
                        )
                    }
                )

        # Full-width insight below the aligned hotspot row
        leading = top_hotspots.iloc[0]

        render_insight(
            "Highest-volume grid cell",
            f"**{leading['grid_location']}** contains "
            f"**{int(leading['total_requests']):,}** sampled requests, "
            f"or **{leading['percentage']:.2f}%** of selected "
            f"requests with valid coordinates."
        )

    # Preserve the borough coverage table
    st.divider()
    st.subheader("Geographic Data Coverage by Borough")

    coverage_df = coverage_df.copy()

    coverage_df["coverage_pct"] = (
        100 * coverage_df["valid_coordinates"]
        / coverage_df["total_requests"]
    )

    if not coverage_df.empty:

        borough_col, coverage_col = st.columns([2, 3])

        with borough_col:

            # Existing coverage results already contain borough totals
            borough_fig = px.bar(
                coverage_df,
                x="total_requests",
                y="borough",
                orientation="h",
                text="total_requests",
                labels={
                    "borough": "Borough",
                    "total_requests": "Sampled Requests"
                },
                title="Complaint Volume by Borough"
            )

            borough_fig.update_yaxes(autorange="reversed")

            borough_fig.update_traces(
                marker_color="#5084A5",
                texttemplate="%{text:,}"
            )

            render_chart(
                borough_fig,
                height=300,
                key="geographic_borough_volume"
            )

        with coverage_col:

            st.dataframe(
                coverage_df.round(2),
                width="stretch",
                height=300,
                hide_index=True,
                column_config={
                    "borough": "Borough",
                    "total_requests": "Total requests",
                    "valid_coordinates": "Valid coordinates",
                    "invalid_coordinates": "Missing / invalid",
                    "coverage_pct": st.column_config.NumberColumn(
                        "Coverage (%)",
                        format="%.2f"
                    )
                }
            )

    else:

        st.info("No borough geographic coverage data is available.")

    # Geographic analysis limitations
    st.caption(
        "Geographic hotspots represent sampled complaint "
        "reporting concentration, not necessarily the "
        "severity of civic problems."
    )

    st.caption(
        "Complaint counts are not adjusted for population "
        "or reporting behaviour. Repeated complaints or "
        "common assigned coordinates may contribute "
        "to unusually concentrated hotspots."
    )
