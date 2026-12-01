provider "aws" {
  region = "eu-west-1"
}

module "logs" {
  source = "../.."

  name              = "example-app-logs"
  expire_after_days = 90

  tags = {
    team = "platform"
  }
}
