terraform {
  required_version = ">= 1.10.0"

  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "2.9.0"
    }
  }
}

locals {
  release_record = {
    artifact_digest = var.artifact_digest
    environment     = var.environment
    owner           = "northstar-platform"
    service         = "northstar-relay"
    version         = var.release_version
  }
}

resource "local_file" "release_record" {
  filename        = "${path.module}/generated/${var.environment}/release.json"
  content         = jsonencode(local.release_record)
  file_permission = "0644"
}

output "release_record_path" {
  value = local_file.release_record.filename
}
