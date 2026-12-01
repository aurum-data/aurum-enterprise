"""Streamlit Executive & Operational Analytics Dashboard (Profile A Local BI)."""

from __future__ import annotations

from pathlib import Path

import duckdb
import plotly.express as px
import streamlit as st

from meridian.config import get_settings

st.set_page_config(
    page_title="Meridian Industrial Systems — Enterprise Data Platform",
    layout="wide",
)

st.title("Meridian Industrial Systems — Executive & Asset Reliability Command Center")
st.caption("Profile A Local Lakehouse Demo (Delta Lake + DuckDB + dbt Core) | 100% Synthetic Data")

settings = get_settings()
db_path = settings.duckdb_path

if not Path(db_path).exists():
    st.error(f"Local DuckDB warehouse not found at `{db_path}`. Run `meridian run --scale small` first.")
    st.stop()

conn = duckdb.connect(str(db_path), read_only=True)
schema_row = conn.execute(
    "SELECT table_schema FROM information_schema.tables WHERE table_name = 'mart_executive_kpi_summary' LIMIT 1"
).fetchone()

if not schema_row:
    st.warning("Gold marts not built yet. Run `meridian run --scale small` to execute dbt models.")
    st.stop()

mart_schema = schema_row[0]
exec_df = conn.execute(f'SELECT * FROM "{mart_schema}".mart_executive_kpi_summary ORDER BY facility_id').df()
rel_df = conn.execute(f'SELECT * FROM "{mart_schema}".mart_asset_reliability ORDER BY total_downtime_hours DESC LIMIT 25').df()
sup_df = conn.execute(f'SELECT * FROM "{mart_schema}".mart_supply_chain_health ORDER BY otif_pct ASC').df()
ml_df = conn.execute(f'SELECT * FROM "{mart_schema}".mart_ml_failure_features ORDER BY failure_risk_score DESC LIMIT 20').df()
conn.close()

# Executive KPI Strip
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Active Assets", f"{int(exec_df['active_asset_count'].sum()):,}")
c2.metric("Total Failures", f"{int(exec_df['failure_count'].sum()):,}")
c3.metric("Total Downtime (hrs)", f"{exec_df['total_downtime_hours'].sum():,.1f}")
c4.metric("Planned Maintenance %", f"{exec_df['planned_maintenance_pct'].mean():.1f}%")
c5.metric("Avg Plant OEE %", f"{exec_df['avg_oee_pct'].mean():.1f}%")

st.divider()

left, right = st.columns(2)
with left:
    st.subheader("Facility Downtime vs. Maintenance Spend")
    fig1 = px.bar(
        exec_df,
        x="facility_name",
        y="total_downtime_hours",
        color="region",
        hover_data=["total_maintenance_cost_usd", "avg_oee_pct", "incident_count"],
        labels={"total_downtime_hours": "Downtime (Hours)", "facility_name": "Facility"},
    )
    st.plotly_chart(fig1, use_container_width=True)

with right:
    st.subheader("Supplier On-Time In-Full (OTIF %) by Tier")
    fig2 = px.bar(
        sup_df.head(15),
        x="supplier_name",
        y="otif_pct",
        color="supplier_tier",
        labels={"otif_pct": "OTIF (%)", "supplier_name": "Supplier"},
    )
    st.plotly_chart(fig2, use_container_width=True)

tab1, tab2, tab3 = st.tabs(["Facility KPI Summary", "Top Risk Assets (ML Features)", "Asset Reliability Detail"])
with tab1:
    st.dataframe(exec_df, use_container_width=True)
with tab2:
    st.caption("Downstream AI/ML consumer table (`mart_ml_failure_features`) fed by governed Gold/Silver pipelines.")
    st.dataframe(ml_df, use_container_width=True)
with tab3:
    st.dataframe(rel_df, use_container_width=True)
