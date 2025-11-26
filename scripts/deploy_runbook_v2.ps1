# Azure Automation Runbook - Container App Update (Clean Secrets)
# Properly handles and cleans up ACR registry secrets

param(
    [Parameter(Mandatory=$false)]
    [string]$ResourceGroupName = "ai-cs-rg",
    
    [Parameter(Mandatory=$false)]
    [string]$RegistryName = "aicsregistry6512",
    
    [Parameter(Mandatory=$false)]
    [string]$ContainerAppName = "ai-cs-agent",
    
    [Parameter(Mandatory=$false)]
    [string]$ImageTag = "latest"
)

Write-Output "====================================="
Write-Output "Container App Auto-Update Runbook"
Write-Output "====================================="
Write-Output "Start Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss UTC')"

try {
    # Connect using Managed Identity
    Write-Output "`n[1/5] Connecting to Azure..."
    $null = Connect-AzAccount -Identity -ErrorAction Stop
    $context = Get-AzContext
    Write-Output "  Connected to subscription: $($context.Subscription.Name)"
    
    # Get ACR credentials
    Write-Output "`n[2/5] Retrieving ACR credentials..."
    $acrCreds = Get-AzContainerRegistryCredential -ResourceGroupName $ResourceGroupName -Name $RegistryName
    $acrPassword = $acrCreds.Password
    
    if (-not $acrPassword) {
        throw "Failed to retrieve ACR credentials"
    }
    Write-Output "  ACR credentials retrieved"
    
    # Build image reference
    $imageReference = "${RegistryName}.azurecr.io/ai-customer-service:${ImageTag}"
    Write-Output "`n[3/5] Target Image: $imageReference"
    
    # Get current Container App configuration
    Write-Output "`n[4/5] Retrieving current configuration..."
    $subscriptionId = $context.Subscription.Id
    $resourcePath = "/subscriptions/$subscriptionId/resourceGroups/$ResourceGroupName/providers/Microsoft.App/containerApps/$ContainerAppName"
    
    $currentConfig = Invoke-AzRestMethod -Path "${resourcePath}?api-version=2023-05-01" -Method GET
    
    if ($currentConfig.StatusCode -ne 200) {
        throw "Failed to get Container App. Status: $($currentConfig.StatusCode)"
    }
    
    $appConfig = $currentConfig.Content | ConvertFrom-Json
    Write-Output "  Current image: $($appConfig.properties.template.containers[0].image)"
    
    # Update configuration
    Write-Output "`n[5/5] Updating Container App..."
    
    # Update image
    $appConfig.properties.template.containers[0].image = $imageReference
    
    # Update revision suffix
    $revisionSuffix = "wh$(Get-Date -Format 'MMddHHmmss')"
    $appConfig.properties.template.revisionSuffix = $revisionSuffix
    
    # Clean up secrets - remove ALL existing secrets and add only the new one
    $registryServer = "${RegistryName}.azurecr.io"
    $secretName = "acr-password"
    
    Write-Output "  Cleaning up old secrets..."
    $appConfig.properties.configuration.secrets = @(
        @{
            name = $secretName
            value = $acrPassword
        }
    )
    
    # Clean up registries - remove all and add only the correct one
    Write-Output "  Configuring registry access..."
    $appConfig.properties.configuration.registries = @(
        @{
            server = $registryServer
            username = $RegistryName
            passwordSecretRef = $secretName
        }
    )
    
    # Send update request
    $updateBody = $appConfig | ConvertTo-Json -Depth 100 -Compress
    
    Write-Output "  Sending update request..."
    $updateResult = Invoke-AzRestMethod -Path "${resourcePath}?api-version=2023-05-01" -Method PUT -Payload $updateBody
    
    if ($updateResult.StatusCode -notin @(200, 201)) {
        $errorContent = $updateResult.Content
        throw "Update failed. Status: $($updateResult.StatusCode), Response: $errorContent"
    }
    
    Write-Output "  Update successful!"
    Write-Output "  New revision: $revisionSuffix"
    
    # Wait a moment for deployment to start
    Start-Sleep -Seconds 5
    
    # Summary
    $appUrl = $appConfig.properties.configuration.ingress.fqdn
    Write-Output "`n====================================="
    Write-Output "SUCCESS - Deployment Complete"
    Write-Output "====================================="
    Write-Output "Container App: $ContainerAppName"
    Write-Output "Image: $imageReference"
    Write-Output "Revision: $revisionSuffix"
    Write-Output "URL: https://$appUrl"
    Write-Output "End Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss UTC')"
    Write-Output "`nThe new revision is being deployed. It may take 1-2 minutes for traffic to switch."
    
} catch {
    Write-Output "`n====================================="
    Write-Output "ERROR - Deployment Failed"
    Write-Output "====================================="
    Write-Output "Message: $($_.Exception.Message)"
    if ($_.ErrorDetails) {
        Write-Output "Details: $($_.ErrorDetails.Message)"
    }
    Write-Output "Stack: $($_.ScriptStackTrace)"
    throw
}
