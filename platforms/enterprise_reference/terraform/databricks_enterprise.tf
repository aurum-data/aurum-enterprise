# ==============================================================================
# Profile D (Reference Design Only) — Databricks Enterprise Unity Catalog & Service Principal
# Requires paid Databricks Enterprise/Premium account; NOT supported on Free Edition.
# ==============================================================================

terraform {
  required_version = ">= 1.7.0"
  required_providers {
    databricks = {
      source  = "databricks/databricks"
      version = "~> 1.50"
    }
  }
}

resource "databricks_service_principal" "meridian_cicd" {
  display_name = "sp-meridian-platform-${var.environment}"
}

resource "databricks_catalog" "meridian" {
  name    = "meridian_${var.environment}"
  comment = "Meridian Enterprise Lakehouse Catalog (${var.environment})"
  properties = {
    environment = var.environment
    owner       = "data-platform-engineering"
  }
}

resource "databricks_schema" "layers" {
  for_each     = toset(["bronze", "silver", "quarantine", "gold"])
  catalog_name = databricks_catalog.meridian.name
  name         = each.value
  comment      = "Meridian ${each.value} medallion layer (${var.environment})"
}

resource "databricks_grants" "gold_analyst_read" {
  schema = "${databricks_catalog.meridian.name}.gold"
  grant {
    principal  = "meridian_data_analysts"
    privileges = ["USE_SCHEMA", "SELECT"]
  }
  grant {
    principal  = databricks_service_principal.meridian_cicd.application_id
    privileges = ["ALL_PRIVILEGES"]
  }
}
