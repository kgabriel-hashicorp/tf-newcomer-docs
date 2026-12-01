# A private PostgreSQL database for the orders service, reachable from the hub network.
#
# It takes two applies. The first asks the hub account for a VPC peering connection and builds the
# database. The network team then accepts the peering request by hand in the hub account. The second
# apply, run with -var peering_accepted=true, adds the routes and the DNS record, and creates the
# database roles over the private connection.

terraform {
  required_version = ">= 1.7.0"

  cloud {
    organization = "example-org"

    workspaces {
      name = "orders-db"
    }
  }

  required_providers {
    aws = {
      source                = "hashicorp/aws"
      version               = ">= 5.0"
      configuration_aliases = [aws.hub]
    }
    postgresql = {
      source  = "cyrilgdn/postgresql"
      version = ">= 1.22"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.6"
    }
  }
}

provider "aws" {
  region              = "eu-central-1"
  allowed_account_ids = [var.app_account_id]
}

# The hub account owns the shared network and the private DNS zone.
provider "aws" {
  alias  = "hub"
  region = "eu-central-1"

  assume_role {
    role_arn = var.hub_dns_role_arn
  }
}

# Connects to the database's private address, so it only works from inside the hub network.
provider "postgresql" {
  host        = aws_db_instance.orders.address
  port        = 5432
  username    = aws_db_instance.orders.username
  password    = random_password.master.result
  sslmode     = "verify-full"
  sslrootcert = var.ca_bundle_file
  superuser   = false
}

variable "app_account_id" {
  description = "AWS account the database lives in."
  type        = string
}

variable "hub_account_id" {
  description = "AWS account that owns the hub VPC and the private DNS zone."
  type        = string
}

variable "hub_vpc_id" {
  description = "ID of the hub VPC to peer with."
  type        = string
}

variable "hub_cidr" {
  description = "CIDR range of the hub VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "hub_dns_role_arn" {
  description = "Role in the hub account that may manage records in the private zone."
  type        = string
}

variable "private_zone_name" {
  description = "Name of the private hosted zone in the hub account."
  type        = string
  default     = "internal.example.com"
}

variable "vpc_id" {
  description = "VPC the database is built in."
  type        = string
}

variable "private_route_table_id" {
  description = "Route table of the database subnets."
  type        = string
}

variable "db_subnet_ids" {
  description = "Private subnets for the database, in at least two Availability Zones."
  type        = list(string)
}

variable "peering_accepted" {
  description = "Set to true for the second apply, once the network team has accepted the peering request."
  type        = bool
  default     = false
}

variable "ca_bundle_file" {
  description = "Path on the machine running Terraform to the RDS certificate bundle (global-bundle.pem)."
  type        = string
  default     = null
}

# ----- First apply -----

resource "aws_vpc_peering_connection" "to_hub" {
  vpc_id        = var.vpc_id
  peer_vpc_id   = var.hub_vpc_id
  peer_owner_id = var.hub_account_id
  auto_accept   = false

  tags = {
    Name = "orders-db-to-hub"
  }
}

resource "random_password" "master" {
  length  = 32
  special = false
}

resource "aws_db_subnet_group" "orders" {
  name       = "orders-db"
  subnet_ids = var.db_subnet_ids
}

resource "aws_security_group" "db" {
  name        = "orders-db"
  description = "PostgreSQL from the hub network"
  vpc_id      = var.vpc_id
}

resource "aws_vpc_security_group_ingress_rule" "from_hub" {
  security_group_id = aws_security_group.db.id
  cidr_ipv4         = var.hub_cidr
  ip_protocol       = "tcp"
  from_port         = 5432
  to_port           = 5432
}

resource "aws_db_instance" "orders" {
  identifier             = "orders"
  engine                 = "postgres"
  engine_version         = "16"
  instance_class         = "db.t4g.medium"
  allocated_storage      = 50
  db_name                = "orders"
  username               = "orders_admin"
  password               = random_password.master.result
  db_subnet_group_name   = aws_db_subnet_group.orders.name
  vpc_security_group_ids = [aws_security_group.db.id]
  publicly_accessible    = false
  storage_encrypted      = true
  deletion_protection    = true
  skip_final_snapshot    = false
}

# ----- Second apply (peering_accepted = true) -----

# Traffic for the hub only flows once the peering connection is active.
resource "aws_route" "to_hub" {
  count = var.peering_accepted ? 1 : 0

  route_table_id            = var.private_route_table_id
  destination_cidr_block    = var.hub_cidr
  vpc_peering_connection_id = aws_vpc_peering_connection.to_hub.id
}

data "aws_route53_zone" "private" {
  count    = var.peering_accepted ? 1 : 0
  provider = aws.hub

  name         = var.private_zone_name
  private_zone = true
}

resource "aws_route53_record" "orders_db" {
  count    = var.peering_accepted ? 1 : 0
  provider = aws.hub

  zone_id = data.aws_route53_zone.private[0].zone_id
  name    = "orders-db.${var.private_zone_name}"
  type    = "CNAME"
  ttl     = 300
  records = [aws_db_instance.orders.address]
}

# Created through the private connection, so they need the route above.
resource "postgresql_role" "app" {
  count = var.peering_accepted ? 1 : 0

  name     = "orders_app"
  login    = true
  password = random_password.app[0].result

  depends_on = [aws_route.to_hub]
}

resource "random_password" "app" {
  count = var.peering_accepted ? 1 : 0

  length  = 32
  special = false
}

resource "postgresql_grant" "app" {
  count = var.peering_accepted ? 1 : 0

  database    = aws_db_instance.orders.db_name
  role        = postgresql_role.app[0].name
  schema      = "public"
  object_type = "table"
  privileges  = ["SELECT", "INSERT", "UPDATE", "DELETE"]
}

output "peering_connection_id" {
  description = "ID of the peering request, to give to the network team."
  value       = aws_vpc_peering_connection.to_hub.id
}

output "db_hostname" {
  description = "Private DNS name applications connect to, once the second apply has run."
  value       = var.peering_accepted ? aws_route53_record.orders_db[0].fqdn : null
}

output "app_password" {
  description = "Password of the orders_app database role."
  value       = var.peering_accepted ? random_password.app[0].result : null
  sensitive   = true
}
