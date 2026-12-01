provider "vault" {}

module "orders_db" {
  source = "../.."

  connection_name = "orders"
  connection_url  = "postgresql://{{username}}:{{password}}@orders-db.internal:5432/orders"
}
