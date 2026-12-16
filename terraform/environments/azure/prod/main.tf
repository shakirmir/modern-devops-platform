provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}

resource "azurerm_resource_group" "platform" {
  name     = var.resource_group_name
  location = var.location
  tags     = local.tags
}

module "acr" {
  source              = "../../../modules/azure-acr"
  name                = var.acr_name
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  sku                 = "Premium"
  tags                = local.tags
}

module "aks" {
  source              = "../../../modules/azure-aks"
  name_prefix         = var.name_prefix
  cluster_name        = var.cluster_name
  resource_group_name = azurerm_resource_group.platform.name
  location            = azurerm_resource_group.platform.location
  acr_id              = module.acr.id
  tags                = local.tags
}
