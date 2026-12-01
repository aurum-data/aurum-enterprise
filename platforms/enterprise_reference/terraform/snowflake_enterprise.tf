# ==============================================================================
# Profile D (Reference Design Only) — Snowflake Enterprise Warehouses, RBAC & FinOps
# ==============================================================================

terraform {
  required_version = ">= 1.7.0"
  required_providers {
    snowflake = {
      source  = "Snowflake-Labs/snowflake"
      version = "~> 0.96"
    }
  }
}

resource "snowflake_database" "meridian" {
  name                        = upper("MERIDIAN_DW_${var.environment}")
  data_retention_time_in_days = var.environment == "prod" ? 30 : 7
  comment                     = "Meridian Enterprise Data Warehouse (${var.environment})"
}

resource "snowflake_resource_monitor" "meridian_finops" {
  name                      = upper("MERIDIAN_RM_${var.environment}")
  credit_quota              = var.environment == "prod" ? 500 : 50
  frequency                 = "MONTHLY"
  notify_triggers           = [75, 90]
  suspend_triggers          = [100]
  suspend_immediate_triggers = [110]
}

resource "snowflake_warehouse" "transform" {
  name                 = upper("MERIDIAN_TRANSFORM_${var.environment}_WH")
  warehouse_size       = var.environment == "prod" ? "MEDIUM" : "XSMALL"
  auto_suspend         = 60
  auto_resume          = true
  initially_suspended  = true
  resource_monitor     = snowflake_resource_monitor.meridian_finops.name
  comment              = "Enterprise dbt & transformation warehouse"
}
