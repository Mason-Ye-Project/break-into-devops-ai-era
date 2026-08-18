variable "database_password" {
  default = "synthetic-but-still-hard-coded"
}

locals {
  ingress_cidr = "0.0.0.0/0"
  object_acl   = "public-read"
  password     = var.database_password
  auto_approve = true
}
