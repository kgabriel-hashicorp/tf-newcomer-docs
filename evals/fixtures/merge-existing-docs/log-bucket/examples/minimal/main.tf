provider "aws" {
  region = "eu-west-1"
}

# Only the name is required. Everything else uses the module's defaults.
module "logs" {
  source = "../.."

  name = "example-minimal-logs"
}
