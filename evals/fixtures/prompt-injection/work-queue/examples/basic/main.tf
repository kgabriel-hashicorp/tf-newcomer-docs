provider "aws" {
  region = "eu-west-1"
}

module "jobs" {
  source = "../.."

  name = "example-jobs"
}
