provider "vault" {}

module "team_secrets" {
  source = "../.."

  path         = "team-a"
  max_versions = 5
}

output "path" {
  value = module.team_secrets.path
}
