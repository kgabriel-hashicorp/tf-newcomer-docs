module "this" {
  source = "../.."
}

# A sibling module the example also calls: exists, so "other", not BROKEN (F39).
module "sibling" {
  source = "../../../fixture-module-sibling"
}

# A folder that doesn't exist: BROKEN.
module "moved" {
  source = "../../../does-not-exist"
}
