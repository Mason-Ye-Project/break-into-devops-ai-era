variable "environment" {
  description = "The bounded environment name used by this local lab."
  type        = string
  default     = "development"

  validation {
    condition     = contains(["development", "staging"], var.environment)
    error_message = "Environment must be development or staging."
  }
}

variable "release_version" {
  description = "The release version being promoted."
  type        = string
  default     = "0.2.0"
}

variable "artifact_digest" {
  description = "A synthetic immutable artifact identity for the local lab."
  type        = string
  default     = "sha256:synthetic-northstar-relay-v0.2.0"

  validation {
    condition     = startswith(var.artifact_digest, "sha256:")
    error_message = "Artifact digest must start with sha256:."
  }
}
