"""Snowpark Python — Downstream Asset Failure Risk Scoring (Profile C).

Engineering Justification for Snowpark Python:
Standard SQL handles all dimensional modeling and KPI aggregation in dbt. Snowpark Python
is used specifically for downstream statistical/ML scoring over `MART_ML_FAILURE_FEATURES`
without moving governed data out of Snowflake.
"""

from __future__ import annotations

import os


def run_snowpark_risk_scoring() -> None:
    """Connect to Snowflake Trial via Snowpark and materialize scored risk tiers."""
    try:
        from snowflake.snowpark import Session
        from snowflake.snowpark import functions as F
    except ImportError as exc:
        raise RuntimeError(
            "Install `snowflake-snowpark-python` only when executing Profile C against a live Snowflake trial."
        ) from exc

    connection_params = {
        "account": os.environ["SNOWFLAKE_ACCOUNT"],
        "user": os.environ["SNOWFLAKE_USER"],
        "password": os.environ["SNOWFLAKE_PASSWORD"],
        "role": os.environ.get("SNOWFLAKE_ROLE", "MERIDIAN_TRANSFORM_ROLE"),
        "warehouse": os.environ.get("SNOWFLAKE_WAREHOUSE", "MERIDIAN_TRANSFORM_WH"),
        "database": os.environ.get("SNOWFLAKE_DATABASE", "MERIDIAN_DW"),
        "schema": "MARTS",
    }

    session = Session.builder.configs(connection_params).create()
    try:
        features = session.table("MERIDIAN_DW.MARTS.MART_ML_FAILURE_FEATURES")
        scored = features.with_column(
            "RECOMMENDED_ACTION",
            F.when(F.col("FAILURE_RISK_SCORE") >= 70, F.lit("IMMEDIATE_INSPECTION"))
            .when(F.col("FAILURE_RISK_SCORE") >= 40, F.lit("SCHEDULE_PREVENTIVE_WO"))
            .otherwise(F.lit("NORMAL_MONITORING")),
        )
        scored.write.mode("overwrite").save_as_table("MERIDIAN_DW.MARTS.MART_ML_ASSET_RISK_SCORES")
        print(f"Materialized MERIDIAN_DW.MARTS.MART_ML_ASSET_RISK_SCORES ({scored.count()} rows)")
    finally:
        session.sql("ALTER WAREHOUSE MERIDIAN_TRANSFORM_WH SUSPEND").collect()
        session.close()


if __name__ == "__main__":
    run_snowpark_risk_scoring()
