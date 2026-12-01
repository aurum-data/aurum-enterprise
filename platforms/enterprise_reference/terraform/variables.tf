# ==============================================================================
# Profile D (Reference Design Only) — Shared Enterprise IaC Variables
# ==============================================================================

variable "environment" {
  type        = string
  description = "Target deployment environment (dev, staging, prod)"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "cloud_region" {
  type        = string
  default     = "us-east-1"
  description = "Single cloud region shared by storage, Databricks, and Snowflake to prevent egress fees"
}

variable "databricks_workspace_url" {
  type        = string
  description = "Enterprise Databricks workspace URL"
}

variable "storage_bucket_arn" {
  type        = string
  description = "Customer-owned S3/ADLS bucket ARN for managed lakehouse & Iceberg tables"
}
