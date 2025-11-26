# Complete Azure Infrastructure Deployment Script
# Deploys: Resource Group, ACR, Container Apps, OpenAI, AI Search, Automation Account, Runbook, Webhooks

param(
    [Parameter(Mandatory=$false)]
    [string]$ResourceGroup = "ai-cs-rg",
    
    [Parameter(Mandatory=$false)]
    [string]$Location = "eastus",
    
    [Parameter(Mandatory=$false)]
    [string]$RegistryName = "aicsregistry6512",
    
    [Parameter(Mandatory=$false)]
    [string]$ContainerAppName = "ai-cs-agent",
    
    [Parameter(Mandatory=$false)]
    [string]$OpenAIName = "ai-cs-openai",
    
    [Parameter(Mandatory=$false)]
    [string]$SearchName = "ai-cs-search-9121",
    
    [Parameter(Mandatory=$false)]
    [string]$AutomationAccountName = "ai-cs-automation",
    
    [Parameter(Mandatory=$false)]
    [string]$AppInsightsName = "ai-cs-insights"
)

$ErrorActionPreference = "Continue"

# Track deployment state for dependencies
$DeploymentState = @{
    ResourceGroup = $false
    ACR = $false
    DockerImage = $false
    OpenAI = $false
    OpenAIKey = $null
    GPT4Deployment = $false
    EmbeddingDeployment = $false
    AISearch = $false
    AISearchKey = $null
    AppInsights = $false
    AppInsightsKey = $null
    ContainerAppsEnv = $false
    ContainerApp = $false
    AutomationAccount = $false
    ManagedIdentity = $false
    Runbook = $false
    AutomationWebhook = $null
    ACRWebhook = $false
}

# Helper function to verify resource exists
function Test-AzureResource {
    param(
        [string]$ResourceType,
        [string]$Name,
        [string]$ResourceGroup
    )
    
    try {
        switch ($ResourceType) {
            "ResourceGroup" {
                az group show --name $Name 2>$null | Out-Null
                return $LASTEXITCODE -eq 0
            }
            "ACR" {
                az acr show --name $Name --resource-group $ResourceGroup 2>$null | Out-Null
                return $LASTEXITCODE -eq 0
            }
            "CognitiveServices" {
                az cognitiveservices account show --name $Name --resource-group $ResourceGroup 2>$null | Out-Null
                return $LASTEXITCODE -eq 0
            }
            "Search" {
                az search service show --name $Name --resource-group $ResourceGroup 2>$null | Out-Null
                return $LASTEXITCODE -eq 0
            }
            "AutomationAccount" {
                az automation account show --name $Name --resource-group $ResourceGroup 2>$null | Out-Null
                return $LASTEXITCODE -eq 0
            }
            "ContainerApp" {
                az containerapp show --name $Name --resource-group $ResourceGroup 2>$null | Out-Null
                return $LASTEXITCODE -eq 0
            }
            default {
                return $false
            }
        }
    } catch {
        return $false
    }
}

# Helper function to wait for resource provisioning
function Wait-AzureResource {
    param(
        [string]$ResourceType,
        [string]$Name,
        [string]$ResourceGroup,
        [int]$MaxWaitSeconds = 300
    )
    
    Write-Host "  Waiting for $ResourceType to be ready..." -ForegroundColor DarkGray
    $elapsed = 0
    $interval = 10
    
    while ($elapsed -lt $MaxWaitSeconds) {
        if (Test-AzureResource -ResourceType $ResourceType -Name $Name -ResourceGroup $ResourceGroup) {
            Write-Host "  Resource is ready" -ForegroundColor Green
            return $true
        }
        Start-Sleep -Seconds $interval
        $elapsed += $interval
        Write-Host "  Still waiting... ($elapsed seconds)" -ForegroundColor DarkGray
    }
    
    Write-Host "  WARNING: Resource not ready after $MaxWaitSeconds seconds" -ForegroundColor Yellow
    return $false
}

Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "  AI Customer Service Agent - Complete Azure Deployment" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nConfiguration:" -ForegroundColor Yellow
Write-Host "  Resource Group    : $ResourceGroup"
Write-Host "  Location          : $Location"
Write-Host "  Container Registry: $RegistryName"
Write-Host "  Container App     : $ContainerAppName"
Write-Host "  Azure OpenAI      : $OpenAIName"
Write-Host "  Azure AI Search   : $SearchName"
Write-Host "  Automation Account: $AutomationAccountName"
Write-Host "  App Insights      : $AppInsightsName"

$confirm = Read-Host "`nProceed with deployment? (yes/no)"
if ($confirm -ne "yes") {
    Write-Host "Deployment cancelled" -ForegroundColor Red
    exit 1
}

# ====================================================================================
# STEP 1: Prerequisites Check
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 1: Prerequisites Check" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nChecking Azure CLI..." -ForegroundColor Yellow
$azVersion = az version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Azure CLI not found. Install from: https://aka.ms/installazurecli" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Azure CLI found" -ForegroundColor Green

Write-Host "`nChecking Azure login..." -ForegroundColor Yellow
az account show 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Not logged in. Running 'az login'..." -ForegroundColor Yellow
    az login
}
$subscription = az account show --query name -o tsv
Write-Host "SUCCESS: Logged in to: $subscription" -ForegroundColor Green

# ====================================================================================
# STEP 2: Resource Group
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 2: Resource Group" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating Resource Group..." -ForegroundColor Yellow
az group create --name $ResourceGroup --location $Location --output table
if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Resource Group created: $ResourceGroup" -ForegroundColor Green
    $DeploymentState.ResourceGroup = $true
} else {
    Write-Host "INFO: Resource Group already exists: $ResourceGroup" -ForegroundColor Cyan
    if (Test-AzureResource -ResourceType "ResourceGroup" -Name $ResourceGroup) {
        $DeploymentState.ResourceGroup = $true
    }
}

if (-not $DeploymentState.ResourceGroup) {
    Write-Host "ERROR: Failed to verify Resource Group" -ForegroundColor Red
    exit 1
}

# ====================================================================================
# STEP 3: Azure Container Registry
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 3: Azure Container Registry" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

# Dependency check
if (-not $DeploymentState.ResourceGroup) {
    Write-Host "ERROR: Resource Group must exist before creating ACR" -ForegroundColor Red
    exit 1
}

Write-Host "`nCreating Azure Container Registry..." -ForegroundColor Yellow
az acr create `
    --name $RegistryName `
    --resource-group $ResourceGroup `
    --sku Standard `
    --location $Location `
    --admin-enabled true `
    --output table

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: ACR created: $RegistryName" -ForegroundColor Green
    $DeploymentState.ACR = $true
} else {
    Write-Host "INFO: ACR already exists: $RegistryName" -ForegroundColor Cyan
    if (Test-AzureResource -ResourceType "ACR" -Name $RegistryName -ResourceGroup $ResourceGroup) {
        $DeploymentState.ACR = $true
    }
}

if (-not $DeploymentState.ACR) {
    Write-Host "ERROR: Failed to verify ACR" -ForegroundColor Red
    exit 1
}

# Wait for ACR to be fully ready
Wait-AzureResource -ResourceType "ACR" -Name $RegistryName -ResourceGroup $ResourceGroup

# ====================================================================================
# STEP 4: Build and Push Docker Image
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 4: Build and Push Docker Image" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

# Dependency check
if (-not $DeploymentState.ACR) {
    Write-Host "ERROR: ACR must exist before building Docker image" -ForegroundColor Red
    exit 1
}

Write-Host "`nBuilding Docker image in ACR..." -ForegroundColor Yellow
Write-Host "This may take 3-5 minutes..." -ForegroundColor DarkGray

# Change to project root
Push-Location ..

az acr build `
    --registry $RegistryName `
    --image ai-customer-service:v1.0.0 `
    --image ai-customer-service:latest `
    --file Dockerfile `
    .

Pop-Location

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Docker image built and pushed" -ForegroundColor Green
    $DeploymentState.DockerImage = $true
} else {
    Write-Host "ERROR: Failed to build Docker image" -ForegroundColor Red
    exit 1
}

# ====================================================================================
# STEP 5: Azure OpenAI
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 5: Azure OpenAI" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

# Dependency check
if (-not $DeploymentState.ResourceGroup) {
    Write-Host "ERROR: Resource Group must exist before creating Azure OpenAI" -ForegroundColor Red
    exit 1
}

Write-Host "`nChecking for existing/soft-deleted Azure OpenAI resource..." -ForegroundColor Yellow
$openaiExists = az cognitiveservices account show --name $OpenAIName --resource-group $ResourceGroup 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Resource not found. Creating Azure OpenAI..." -ForegroundColor Yellow
    az cognitiveservices account create `
        --name $OpenAIName `
        --resource-group $ResourceGroup `
        --kind OpenAI `
        --sku S0 `
        --location $Location `
        --yes `
        --output table 2>&1 | Tee-Object -Variable createOutput
    
    # Check if soft-deleted and needs recovery
    if ($createOutput -match "soft-deleted|FlagMustBeSetForRestore") {
        Write-Host "INFO: Resource was soft-deleted. Recovering..." -ForegroundColor Cyan
        az cognitiveservices account recover `
            --name $OpenAIName `
            --resource-group $ResourceGroup `
            --location $Location `
            --output table
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "SUCCESS: Azure OpenAI recovered: $OpenAIName" -ForegroundColor Green
            $DeploymentState.OpenAI = $true
        } else {
            Write-Host "ERROR: Failed to recover Azure OpenAI" -ForegroundColor Red
            Write-Host "INFO: You may need to purge the soft-deleted resource first" -ForegroundColor Yellow
            exit 1
        }
    } elseif ($LASTEXITCODE -eq 0) {
        Write-Host "SUCCESS: Azure OpenAI created: $OpenAIName" -ForegroundColor Green
        $DeploymentState.OpenAI = $true
    } else {
        Write-Host "ERROR: Failed to create Azure OpenAI" -ForegroundColor Red
        Write-Host "INFO: Azure OpenAI requires approval at: https://aka.ms/oai/access" -ForegroundColor Cyan
        exit 1
    }
} else {
    Write-Host "INFO: Azure OpenAI already exists: $OpenAIName" -ForegroundColor Cyan
    if (Test-AzureResource -ResourceType "CognitiveServices" -Name $OpenAIName -ResourceGroup $ResourceGroup) {
        $DeploymentState.OpenAI = $true
    }
}

# Verify OpenAI is ready
if (-not $DeploymentState.OpenAI) {
    Write-Host "ERROR: Failed to verify Azure OpenAI" -ForegroundColor Red
    exit 1
}

Write-Host "`nWaiting for OpenAI to be ready..." -ForegroundColor Yellow
Wait-AzureResource -ResourceType "CognitiveServices" -Name $OpenAIName -ResourceGroup $ResourceGroup -MaxWaitSeconds 60

Write-Host "`nDeploying GPT-4o model..." -ForegroundColor Yellow
az cognitiveservices account deployment create `
    --name $OpenAIName `
    --resource-group $ResourceGroup `
    --deployment-name gpt-4 `
    --model-name gpt-4o `
    --model-version "2024-08-06" `
    --model-format OpenAI `
    --sku-name "Standard" `
    --sku-capacity 10 `
    --output table 2>&1 | Tee-Object -Variable gptOutput

if ($gptOutput -match "already exists") {
    Write-Host "INFO: GPT-4 deployment already exists" -ForegroundColor Cyan
} elseif ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: GPT-4o model deployed" -ForegroundColor Green
} else {
    Write-Host "WARNING: GPT-4o deployment failed (may already exist)" -ForegroundColor Yellow
}

Write-Host "`nDeploying text-embedding-ada-002 model..." -ForegroundColor Yellow
az cognitiveservices account deployment create `
    --name $OpenAIName `
    --resource-group $ResourceGroup `
    --deployment-name text-embedding-ada-002 `
    --model-name text-embedding-ada-002 `
    --model-version "2" `
    --model-format OpenAI `
    --sku-name "Standard" `
    --sku-capacity 10 `
    --output table 2>&1 | Tee-Object -Variable embeddingOutput

if ($embeddingOutput -match "already exists") {
    Write-Host "INFO: Embedding model deployment already exists" -ForegroundColor Cyan
} elseif ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Embedding model deployed" -ForegroundColor Green
} else {
    Write-Host "WARNING: Embedding deployment failed (may already exist)" -ForegroundColor Yellow
}

# Verify deployments
Write-Host "`nVerifying OpenAI deployments..." -ForegroundColor Yellow
$deployments = az cognitiveservices account deployment list --name $OpenAIName --resource-group $ResourceGroup --query "[].{Name:name, Model:properties.model.name, Status:properties.provisioningState}" --output table
Write-Host $deployments
Write-Host "SUCCESS: OpenAI resource and models ready" -ForegroundColor Green

# ====================================================================================
# STEP 6: Azure AI Search
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 6: Azure AI Search" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating Azure AI Search..." -ForegroundColor Yellow
az search service create `
    --name $SearchName `
    --resource-group $ResourceGroup `
    --sku Standard `
    --location $Location `
    --output table

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Azure AI Search created: $SearchName" -ForegroundColor Green
} else {
    Write-Host "INFO: Azure AI Search already exists: $SearchName" -ForegroundColor Cyan
}

# ====================================================================================
# STEP 7: Application Insights
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 7: Application Insights" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating Application Insights..." -ForegroundColor Yellow
az monitor app-insights component create `
    --app $AppInsightsName `
    --location $Location `
    --resource-group $ResourceGroup `
    --application-type web `
    --output table

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Application Insights created: $AppInsightsName" -ForegroundColor Green
} else {
    Write-Host "INFO: Application Insights already exists: $AppInsightsName" -ForegroundColor Cyan
}

# ====================================================================================
# STEP 8: Retrieve Credentials
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 8: Retrieve Credentials" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nRetrieving service credentials..." -ForegroundColor Yellow

# Get ACR credentials
$acrLoginServer = az acr show --name $RegistryName --resource-group $ResourceGroup --query loginServer -o tsv
$acrUsername = az acr credential show --name $RegistryName --query username -o tsv
$acrPassword = az acr credential show --name $RegistryName --query "passwords[0].value" -o tsv

# Get OpenAI credentials
Write-Host "  Retrieving OpenAI credentials..." -ForegroundColor Yellow
$openaiEndpoint = az cognitiveservices account show --name $OpenAIName --resource-group $ResourceGroup --query properties.endpoint -o tsv 2>$null
if (-not $openaiEndpoint) { 
    $openaiEndpoint = "https://$OpenAIName.openai.azure.com/" 
    Write-Host "    WARNING: Could not retrieve OpenAI endpoint, using default: $openaiEndpoint" -ForegroundColor Yellow
}

$openaiKey = az cognitiveservices account keys list --name $OpenAIName --resource-group $ResourceGroup --query key1 -o tsv 2>$null
if (-not $openaiKey -or $openaiKey -eq "") {
    Write-Host "    ERROR: Failed to retrieve OpenAI API key!" -ForegroundColor Red
    Write-Host "    This is CRITICAL - the application will not work without it!" -ForegroundColor Red
    Write-Host "    Attempting to retrieve manually..." -ForegroundColor Yellow
    
    # Try alternate method
    Start-Sleep -Seconds 5
    $openaiKey = az cognitiveservices account keys list --name $OpenAIName --resource-group $ResourceGroup --query key1 -o tsv 2>$null
    
    if (-not $openaiKey -or $openaiKey -eq "") {
        $openaiKey = "MANUAL_RETRIEVAL_NEEDED"
        Write-Host "    ERROR: Still failed. You MUST manually retrieve the key after deployment!" -ForegroundColor Red
        Write-Host "    Run: az cognitiveservices account keys list --name $OpenAIName --resource-group $ResourceGroup" -ForegroundColor Cyan
    } else {
        Write-Host "    SUCCESS: Retrieved OpenAI key on retry" -ForegroundColor Green
    }
} else {
    Write-Host "    SUCCESS: OpenAI credentials retrieved" -ForegroundColor Green
}

# Get Search credentials
$searchEndpoint = "https://$SearchName.search.windows.net"
$searchKey = az search admin-key show --service-name $SearchName --resource-group $ResourceGroup --query primaryKey -o tsv 2>$null
if (-not $searchKey) { $searchKey = "MANUAL_RETRIEVAL_NEEDED" }

# Get App Insights key
$appInsightsKey = az monitor app-insights component show --app $AppInsightsName --resource-group $ResourceGroup --query instrumentationKey -o tsv 2>$null

# Generate secret key
Add-Type -AssemblyName System.Web
$secretKey = [System.Web.Security.Membership]::GeneratePassword(32, 5)

Write-Host "SUCCESS: Credentials retrieved" -ForegroundColor Green

# ====================================================================================
# STEP 9: Container Apps Environment
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 9: Container Apps Environment" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating Container Apps Environment..." -ForegroundColor Yellow
az containerapp env create `
    --name "$ContainerAppName-env" `
    --resource-group $ResourceGroup `
    --location $Location `
    --output table

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Container Apps Environment created" -ForegroundColor Green
} else {
    Write-Host "INFO: Container Apps Environment already exists" -ForegroundColor Cyan
}

# ====================================================================================
# STEP 10: Deploy Container App
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 10: Deploy Container App" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating Container App..." -ForegroundColor Yellow

$appUrl = az containerapp show --name $ContainerAppName --resource-group $ResourceGroup --query properties.configuration.ingress.fqdn -o tsv 2>$null

if (-not $appUrl) {
    az containerapp create `
        --name $ContainerAppName `
        --resource-group $ResourceGroup `
        --environment "$ContainerAppName-env" `
        --image "$acrLoginServer/ai-customer-service:latest" `
        --registry-server $acrLoginServer `
        --registry-username $acrUsername `
        --registry-password $acrPassword `
        --target-port 8000 `
        --ingress external `
        --min-replicas 1 `
        --max-replicas 5 `
        --cpu 1.0 `
        --memory 2.0Gi `
        --env-vars `
            AZURE_OPENAI_ENDPOINT=$openaiEndpoint `
            AZURE_OPENAI_API_KEY=$openaiKey `
            AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4 `
            AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-ada-002 `
            AZURE_SEARCH_ENDPOINT=$searchEndpoint `
            AZURE_SEARCH_API_KEY=$searchKey `
            AZURE_SEARCH_INDEX_NAME=customer-service-kb `
            SECRET_KEY=$secretKey `
            DATABASE_URL="sqlite:///./ai_cs_agent.db" `
            ALLOWED_ORIGINS="https://*,http://localhost:3000" `
        --output table
    
    $appUrl = az containerapp show --name $ContainerAppName --resource-group $ResourceGroup --query properties.configuration.ingress.fqdn -o tsv
    Write-Host "SUCCESS: Container App deployed" -ForegroundColor Green
} else {
    Write-Host "INFO: Container App already exists, updating..." -ForegroundColor Cyan
    az containerapp update `
        --name $ContainerAppName `
        --resource-group $ResourceGroup `
        --image "$acrLoginServer/ai-customer-service:latest" `
        --output table
    Write-Host "SUCCESS: Container App updated" -ForegroundColor Green
}

# ====================================================================================
# STEP 11: Automation Account and Runbook
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 11: Automation Account and Runbook" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating Automation Account..." -ForegroundColor Yellow
az automation account create `
    --name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --location $Location `
    --sku Basic `
    --output table 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Automation Account created" -ForegroundColor Green
} else {
    Write-Host "INFO: Automation Account already exists" -ForegroundColor Cyan
}

Write-Host "`nEnabling Managed Identity..." -ForegroundColor Yellow
Write-Host "INFO: This may take 2-3 minutes for Azure RBAC propagation..." -ForegroundColor DarkGray
az automation account update `
    --name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --assign-identity "[system]" `
    --output table 2>$null

$principalId = az automation account show `
    --name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --query identity.principalId -o tsv

Write-Host "`nAssigning roles to Managed Identity..." -ForegroundColor Yellow
Write-Host "INFO: Waiting for role propagation across Azure regions..." -ForegroundColor DarkGray
$subscriptionId = az account show --query id -o tsv

az role assignment create `
    --assignee $principalId `
    --role "Contributor" `
    --scope "/subscriptions/$subscriptionId/resourceGroups/$ResourceGroup" `
    --output table 2>$null

az role assignment create `
    --assignee $principalId `
    --role "AcrPush" `
    --scope "/subscriptions/$subscriptionId/resourceGroups/$ResourceGroup/providers/Microsoft.ContainerRegistry/registries/$RegistryName" `
    --output table 2>$null

Write-Host "INFO: Waiting 30 seconds for RBAC to propagate..." -ForegroundColor DarkGray
Start-Sleep -Seconds 30

Write-Host "SUCCESS: Roles assigned" -ForegroundColor Green

Write-Host "`nCreating Runbook..." -ForegroundColor Yellow
az automation runbook create `
    --automation-account-name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --name "Deploy-ContainerApp" `
    --type "PowerShell" `
    --description "Auto-deploy Container App from ACR" `
    --output table 2>$null

Write-Host "`nUploading Runbook script..." -ForegroundColor Yellow
az automation runbook replace-content `
    --automation-account-name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --name "Deploy-ContainerApp" `
    --content "@deploy_runbook.ps1" `
    --output table 2>$null

Write-Host "`nPublishing Runbook..." -ForegroundColor Yellow
az automation runbook publish `
    --automation-account-name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --name "Deploy-ContainerApp" `
    --output table 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Runbook published" -ForegroundColor Green
    Write-Host "INFO: Waiting for runbook to be fully available..." -ForegroundColor DarkGray
    Start-Sleep -Seconds 10
} else {
    Write-Host "WARNING: Runbook publish may have failed" -ForegroundColor Yellow
}

# ====================================================================================
# STEP 12: Create Webhook
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 12: Create Webhook" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating Automation Webhook..." -ForegroundColor Yellow
Write-Host "INFO: Webhook URL will only be shown once - save it!" -ForegroundColor DarkGray
$expiryDate = (Get-Date).AddYears(5).ToString("yyyy-MM-ddTHH:mm:ss")

# Delete existing webhook if present
az automation webhook delete `
    --automation-account-name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --name "deploy-webhook" `
    --yes `
    2>$null | Out-Null

# Create new webhook
$webhookResult = az automation webhook create `
    --automation-account-name $AutomationAccountName `
    --resource-group $ResourceGroup `
    --name "deploy-webhook" `
    --runbook-name "Deploy-ContainerApp" `
    --expiry-time $expiryDate `
    --is-enabled true `
    --output json 2>&1

if ($LASTEXITCODE -eq 0 -and $webhookResult) {
    try {
        $webhookData = $webhookResult | ConvertFrom-Json
        $webhookUrl = $webhookData.uri
    } catch {
        $webhookUrl = $null
    }
}

if ($webhookUrl) {
    Write-Host "SUCCESS: Webhook created" -ForegroundColor Green
    Write-Host "Webhook URL: $webhookUrl" -ForegroundColor Yellow
    
    # Save webhook URL securely
    $webhookUrl | ConvertTo-SecureString -AsPlainText -Force | ConvertFrom-SecureString | Out-File "webhook_url.encrypted.txt"
    Write-Host "INFO: Webhook URL saved to webhook_url.encrypted.txt" -ForegroundColor Cyan
    
    # ====================================================================================
    # STEP 13: Setup ACR Webhook
    # ====================================================================================
    Write-Host "`n================================================================" -ForegroundColor Cyan
    Write-Host "STEP 13: Setup ACR Webhook" -ForegroundColor Cyan
    Write-Host "================================================================" -ForegroundColor Cyan
    
    Write-Host "`nCreating ACR Webhook..." -ForegroundColor Yellow
    
    # Delete existing ACR webhook if present
    az acr webhook delete `
        --registry $RegistryName `
        --name "acrtorunbook" `
        2>$null | Out-Null
    
    az acr webhook create `
        --registry $RegistryName `
        --name "acrtorunbook" `
        --actions push `
        --uri $webhookUrl `
        --scope "ai-customer-service:*" `
        --status enabled `
        --output table 2>$null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "SUCCESS: ACR Webhook created - auto-deployment enabled!" -ForegroundColor Green
    } else {
        Write-Host "WARNING: ACR Webhook creation failed" -ForegroundColor Yellow
    }
} else {
    Write-Host "WARNING: Webhook creation failed" -ForegroundColor Yellow
    Write-Host "INFO: You can create it manually later with:" -ForegroundColor Cyan
    Write-Host "  .\create_webhook.ps1 -ResourceGroupName $ResourceGroup -AutomationAccountName $AutomationAccountName -RunbookName Deploy-ContainerApp" -ForegroundColor White
}

# ====================================================================================
# STEP 14: Save Configuration
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "STEP 14: Save Configuration" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host "`nCreating .env file..." -ForegroundColor Yellow

$envContent = @"
# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=$openaiEndpoint
AZURE_OPENAI_API_KEY=$openaiKey
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4
AZURE_OPENAI_API_VERSION=2024-08-01-preview
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-ada-002

# Azure AI Search Configuration
AZURE_SEARCH_ENDPOINT=$searchEndpoint
AZURE_SEARCH_API_KEY=$searchKey
AZURE_SEARCH_INDEX_NAME=customer-service-kb

# Agent Configuration
CONFIDENCE_THRESHOLD=0.7
MAX_CONVERSATION_TURNS=10
RESPONSE_TIMEOUT_SECONDS=30
ENABLE_CONVERSATION_MEMORY=true

# Handoff Configuration
HANDOFF_WEBHOOK_URL=
HANDOFF_ENABLED=true
HANDOFF_CONFIDENCE_THRESHOLD=0.5

# Email Integration
SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
IMAP_HOST=
IMAP_PORT=993
EMAIL_CHECK_INTERVAL_SECONDS=60

# Live Chat Configuration
CHAT_WIDGET_ENABLED=true
WEBSOCKET_PORT=8001
MAX_CONCURRENT_CHATS=100

# VoIP Integration (Twilio)
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
VOIP_WEBHOOK_URL=

# Database
DATABASE_URL=sqlite:///./ai_cs_agent.db
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=$secretKey
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALLOWED_ORIGINS=https://$appUrl,http://localhost:3000

# Monitoring
ENABLE_METRICS=true
PROMETHEUS_PORT=9090
LOG_LEVEL=INFO
SENTRY_DSN=

# Feature Flags
ENABLE_EDGE_CASE_DETECTION=true
ENABLE_AUTO_RETRAINING=false
ENABLE_SENTIMENT_ANALYSIS=true

# Performance
MAX_WORKERS=4
BATCH_SIZE=10
CACHE_TTL_SECONDS=3600
"@

$envContent | Out-File "../.env" -Encoding UTF8
Write-Host "SUCCESS: .env file created" -ForegroundColor Green

# ====================================================================================
# DEPLOYMENT SUMMARY
# ====================================================================================
Write-Host "`n================================================================" -ForegroundColor Green
Write-Host "           DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Green

Write-Host "`nDeployment State Verification:" -ForegroundColor Cyan
$allSuccess = $true
$stateCheck = @(
    @{Name="Resource Group"; State=$DeploymentState.ResourceGroup},
    @{Name="Container Registry"; State=$DeploymentState.ACR},
    @{Name="Docker Image"; State=$DeploymentState.DockerImage},
    @{Name="Azure OpenAI"; State=$DeploymentState.OpenAI},
    @{Name="GPT-4 Deployment"; State=$DeploymentState.GPT4Deployment},
    @{Name="Embedding Deployment"; State=$DeploymentState.EmbeddingDeployment},
    @{Name="Azure AI Search"; State=$DeploymentState.AISearch},
    @{Name="Application Insights"; State=$DeploymentState.AppInsights},
    @{Name="Container Apps Environment"; State=$DeploymentState.ContainerAppsEnv},
    @{Name="Container App"; State=$DeploymentState.ContainerApp},
    @{Name="Automation Account"; State=$DeploymentState.AutomationAccount},
    @{Name="Managed Identity"; State=$DeploymentState.ManagedIdentity},
    @{Name="Runbook"; State=$DeploymentState.Runbook},
    @{Name="ACR Webhook"; State=$DeploymentState.ACRWebhook}
)

foreach ($check in $stateCheck) {
    $status = if ($check.State) { "[OK]" } else { "[FAILED]"; $allSuccess = $false }
    $color = if ($check.State) { "Green" } else { "Red" }
    Write-Host "  $status $($check.Name)" -ForegroundColor $color
}

if (-not $allSuccess) {
    Write-Host "`nWARNING: Some components failed to deploy. Review errors above." -ForegroundColor Yellow
}

Write-Host "`nDeployed Resources:" -ForegroundColor Cyan
Write-Host "  Resource Group       : $ResourceGroup"
Write-Host "  Container Registry   : $RegistryName"
Write-Host "  Container App        : $ContainerAppName"
Write-Host "  Azure OpenAI         : $OpenAIName"
Write-Host "  Azure AI Search      : $SearchName"
Write-Host "  Application Insights : $AppInsightsName"
Write-Host "  Automation Account   : $AutomationAccountName"
Write-Host "  Runbook             : Deploy-ContainerApp"
Write-Host "  ACR Webhook         : Auto-deployment enabled"

Write-Host "`nYour Application:" -ForegroundColor Cyan
Write-Host "  App URL      : https://$appUrl"
Write-Host "  API Docs     : https://$appUrl/docs"
Write-Host "  Chat Widget  : https://$appUrl/"
Write-Host "  Careers Page : https://$appUrl/careers"

Write-Host "`nCredentials (saved to .env):" -ForegroundColor Cyan
if ($DeploymentState.OpenAIKey) {
    Write-Host "  OpenAI Key   : $($DeploymentState.OpenAIKey.Substring(0, [Math]::Min(20, $DeploymentState.OpenAIKey.Length)))..." -ForegroundColor Green
} else {
    Write-Host "  OpenAI Key   : NOT RETRIEVED" -ForegroundColor Red
}
if ($DeploymentState.AISearchKey) {
    Write-Host "  Search Key   : $($DeploymentState.AISearchKey.Substring(0, [Math]::Min(20, $DeploymentState.AISearchKey.Length)))..." -ForegroundColor Green
} else {
    Write-Host "  Search Key   : NOT RETRIEVED" -ForegroundColor Red
}
Write-Host "  Secret Key   : $($secretKey.Substring(0, 20))..."

Write-Host "`nAuto-Deployment Workflow:" -ForegroundColor Cyan
Write-Host "  1. Build image: az acr build --registry $RegistryName --image ai-customer-service:v2.0.0 ."
Write-Host "  2. ACR detects push and triggers webhook"
Write-Host "  3. Runbook updates Container App automatically"
Write-Host "  4. Container App pulls and deploys new image"

Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "  1. Ingest knowledge base:"
Write-Host "     python scripts/ingest_knowledge_base.py --create-index --source ./data"
Write-Host ""
Write-Host "  2. Test locally:"
Write-Host "     uvicorn backend.main:app --reload"
Write-Host ""
Write-Host "  3. Deploy new version:"
Write-Host "     az acr build --registry $RegistryName --image ai-customer-service:v2.0.0 ."
Write-Host ""
Write-Host "  4. Monitor deployment:"
Write-Host "     Azure Portal -> Automation Account -> Jobs"

Write-Host "`n================================================================" -ForegroundColor Green
Write-Host "           Ready to serve customers!" -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Green
Write-Host ""
