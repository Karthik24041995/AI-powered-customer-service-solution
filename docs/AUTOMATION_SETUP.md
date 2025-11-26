# Azure Automation Runbook Setup Guide

This guide shows how to set up automated deployments using Azure Automation Runbooks.

## Architecture

```
Code Change → GitHub Push → GitHub Actions → Webhook → Azure Automation Runbook
                                                              ↓
                                                         ACR Build
                                                              ↓
                                                    Container App Update
```

## Prerequisites

- Azure CLI installed
- Azure subscription with permissions to create Automation Accounts
- Azure Container Registry (ACR) already set up
- Azure Container Apps already deployed

## Step 1: Create Automation Account

```powershell
cd scripts
.\setup_automation.ps1 `
    -ResourceGroupName "ai-cs-rg" `
    -AutomationAccountName "ai-cs-automation" `
    -Location "eastus" `
    -RegistryName "aicsregistry6512" `
    -ContainerAppName "ai-cs-agent"
```

This script:
- ✅ Creates Azure Automation Account
- ✅ Enables System-Assigned Managed Identity
- ✅ Assigns Contributor role to resource group
- ✅ Assigns AcrPush role to container registry

## Step 2: Create and Publish Runbook

### 2.1 Create the Runbook

```powershell
az automation runbook create \
    --automation-account-name "ai-cs-automation" \
    --resource-group "ai-cs-rg" \
    --name "Deploy-ContainerApp" \
    --type "PowerShell" \
    --description "Auto-deploy Container App from ACR"
```

### 2.2 Upload Runbook Script

```powershell
az automation runbook replace-content \
    --automation-account-name "ai-cs-automation" \
    --resource-group "ai-cs-rg" \
    --name "Deploy-ContainerApp" \
    --content "@scripts/deploy_runbook.ps1"
```

### 2.3 Publish the Runbook

```powershell
az automation runbook publish \
    --automation-account-name "ai-cs-automation" \
    --resource-group "ai-cs-rg" \
    --name "Deploy-ContainerApp"
```

## Step 3: Create Webhook

```powershell
.\create_webhook.ps1 `
    -ResourceGroupName "ai-cs-rg" `
    -AutomationAccountName "ai-cs-automation" `
    -RunbookName "Deploy-ContainerApp" `
    -WebhookName "deploy-webhook"
```

**Important:** Save the webhook URL! It's only shown once.

## Step 4: Configure GitHub Secrets

Add the webhook URL to GitHub repository secrets:

1. Go to GitHub repository → Settings → Secrets and variables → Actions
2. Click "New repository secret"
3. Name: `AZURE_WEBHOOK_URL`
4. Value: (paste the webhook URL from Step 3)

## Step 5: Test Manual Deployment

```powershell
# Read webhook URL from encrypted file (or paste it directly)
$webhookUrl = "YOUR_WEBHOOK_URL_HERE"

.\trigger_deployment.ps1 -WebhookUrl $webhookUrl -ImageTag "v1.0.0"
```

## Step 6: Monitor Deployment

### Via Azure Portal:
1. Go to Azure Portal
2. Navigate to: Automation Accounts → ai-cs-automation → Jobs
3. Click on the latest job to see logs

### Via Azure CLI:
```powershell
# List recent jobs
az automation job list \
    --automation-account-name "ai-cs-automation" \
    --resource-group "ai-cs-rg" \
    --output table

# Get job output
az automation job show \
    --automation-account-name "ai-cs-automation" \
    --resource-group "ai-cs-rg" \
    --name "JOB_ID"
```

## Automated Deployment Workflow

### On Git Push to Main Branch:

1. **Developer pushes code** to main branch
2. **GitHub Actions triggers** (`.github/workflows/auto-deploy.yml`)
3. **Webhook calls** Azure Automation Runbook
4. **Runbook executes**:
   - Builds Docker image in ACR
   - Updates Container App with new image
   - Creates new revision with timestamp
5. **Container App** automatically pulls new image
6. **Zero downtime** - traffic shifts to new revision

## Manual Trigger Options

### Option 1: PowerShell Script
```powershell
.\trigger_deployment.ps1 -WebhookUrl "YOUR_WEBHOOK_URL" -ImageTag "v2.0.0"
```

### Option 2: cURL Command
```bash
curl -X POST 'YOUR_WEBHOOK_URL' \
  -H 'Content-Type: application/json' \
  -d '{"ImageTag": "v2.0.0"}'
```

### Option 3: GitHub Actions (Manual Dispatch)
1. Go to GitHub → Actions → "Auto Deploy to Azure"
2. Click "Run workflow"
3. Enter image tag (optional)
4. Click "Run workflow"

## Scheduled Deployments (Optional)

To deploy on a schedule (e.g., nightly builds):

```powershell
az automation schedule create \
    --automation-account-name "ai-cs-automation" \
    --resource-group "ai-cs-rg" \
    --name "nightly-deploy" \
    --frequency "Day" \
    --interval 1 \
    --start-time "2025-11-27T02:00:00Z" \
    --time-zone "UTC"

az automation job-schedule create \
    --automation-account-name "ai-cs-automation" \
    --resource-group "ai-cs-rg" \
    --runbook-name "Deploy-ContainerApp" \
    --schedule-name "nightly-deploy"
```

## Cost Optimization

### Automation Account Pricing:
- **Basic Tier**: Free for first 500 minutes/month
- **Additional minutes**: $0.002 per minute
- **Typical deployment**: ~3-5 minutes
- **Monthly cost** (10 deployments): ~$0.10

### ACR Build Pricing:
- **Standard tier**: $0.167/day
- **Build minutes**: Included
- **Storage**: $0.10/GB/month

## Troubleshooting

### Issue: Runbook fails with "Unauthorized"
**Solution:** Verify Managed Identity has correct role assignments:
```powershell
az role assignment list --assignee PRINCIPAL_ID --output table
```

### Issue: ACR build fails
**Solution:** Check ACR quota and repository URL:
```powershell
az acr show --name aicsregistry6512 --query storageAccount
```

### Issue: Container App not updating
**Solution:** Verify image exists in ACR:
```powershell
az acr repository show-tags --name aicsregistry6512 --repository ai-customer-service
```

## Security Best Practices

1. ✅ **Use Managed Identity** - No credentials in code
2. ✅ **Rotate webhook URL** - Set expiry and regenerate periodically
3. ✅ **Least privilege** - Assign only necessary roles
4. ✅ **Monitor jobs** - Set up alerts for failed deployments
5. ✅ **Encrypt secrets** - Use Azure Key Vault for sensitive data

## Next Steps

- Set up Azure Monitor alerts for failed deployments
- Add email/Teams notifications on deployment completion
- Implement blue-green deployment strategy
- Add automated testing before deployment
- Set up rollback automation for failed deployments
