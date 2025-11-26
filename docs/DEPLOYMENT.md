# Deployment Guide - AI Customer Service Agent

## Prerequisites
- Azure CLI installed and logged in (`az login`)
- Docker installed (for Container Apps option)
- Azure subscription with permissions to create resources

## Deployment Options

### Option 1: Azure Container Apps (Recommended)
**Best for:** Scalable, serverless deployment with auto-scaling

**Steps:**
```powershell
# Run the deployment script
.\scripts\deploy_container_app.ps1
```

**Features:**
- ✅ Auto-scaling (1-5 replicas)
- ✅ HTTPS by default
- ✅ Zero cold start
- ✅ Pay per use
- ✅ Built-in load balancing

**Cost:** ~$30-50/month (Basic tier)

---

### Option 2: Azure App Service
**Best for:** Simple deployment, familiar Web App experience

**Steps:**
```powershell
# Run the deployment script
.\scripts\deploy_app_service.ps1
```

**Features:**
- ✅ Easy deployment
- ✅ Built-in CI/CD
- ✅ Custom domain support
- ✅ App Service plans

**Cost:** ~$13/month (B1 tier)

---

### Option 3: Azure Kubernetes Service (AKS)
**Best for:** Enterprise, complex orchestration needs

```powershell
# Create AKS cluster
az aks create \
  --resource-group ai-cs-rg \
  --name ai-cs-aks \
  --node-count 2 \
  --enable-managed-identity \
  --generate-ssh-keys

# Get credentials
az aks get-credentials --resource-group ai-cs-rg --name ai-cs-aks

# Build and push image
docker build -t ai-customer-service:latest .
docker tag ai-customer-service:latest aicsregistry.azurecr.io/ai-customer-service:latest
docker push aicsregistry.azurecr.io/ai-customer-service:latest

# Deploy to AKS
kubectl apply -f k8s/deployment.yaml
```

**Cost:** ~$150+/month

---

## Post-Deployment Configuration

### 1. Custom Domain (Optional)
```powershell
# For Container Apps
az containerapp hostname add \
  --name ai-cs-agent \
  --resource-group ai-cs-rg \
  --hostname yourdomain.com

# For App Service
az webapp config hostname add \
  --webapp-name ai-cs-agent \
  --resource-group ai-cs-rg \
  --hostname yourdomain.com
```

### 2. SSL Certificate (Managed)
Azure provides free managed SSL certificates for both Container Apps and App Service.

### 3. Application Insights (Monitoring)
```powershell
# Create Application Insights
az monitor app-insights component create \
  --app ai-cs-insights \
  --location eastus \
  --resource-group ai-cs-rg

# Get instrumentation key
$instrumentationKey = az monitor app-insights component show \
  --app ai-cs-insights \
  --resource-group ai-cs-rg \
  --query instrumentationKey -o tsv

# Add to app settings
az containerapp update \
  --name ai-cs-agent \
  --resource-group ai-cs-rg \
  --set-env-vars "APPINSIGHTS_INSTRUMENTATIONKEY=$instrumentationKey"
```

### 4. Scale Settings
```powershell
# Container Apps - Auto-scale
az containerapp update \
  --name ai-cs-agent \
  --resource-group ai-cs-rg \
  --min-replicas 2 \
  --max-replicas 10

# App Service - Scale up
az appservice plan update \
  --name ai-cs-plan \
  --resource-group ai-cs-rg \
  --sku P1V2  # Premium tier
```

---

## Environment Variables

Ensure these are set in your deployment:
```
AZURE_OPENAI_ENDPOINT=https://ai-cs-openai.openai.azure.com/
AZURE_OPENAI_API_KEY=<your-key>
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-ada-002
AZURE_SEARCH_ENDPOINT=https://ai-cs-search-9121.search.windows.net
AZURE_SEARCH_API_KEY=<your-key>
SECRET_KEY=<random-secret>
ALLOWED_ORIGINS=["https://yourdomain.com"]
```

---

## Security Checklist

- [ ] Change `SECRET_KEY` to a strong random value
- [ ] Update `ALLOWED_ORIGINS` to your actual domain
- [ ] Enable Azure AD authentication (optional)
- [ ] Configure managed identities instead of API keys
- [ ] Enable Azure Front Door for DDoS protection
- [ ] Set up Azure Key Vault for secrets
- [ ] Configure rate limiting
- [ ] Enable diagnostic logging

---

## Testing Deployment

```powershell
# Test health endpoint
curl https://your-app-url/health

# Test chat API
curl -X POST https://your-app-url/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test", "message": "Hello"}'

# Access UI
# Open: https://your-app-url/
```

---

## CI/CD Pipeline (GitHub Actions)

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy to Azure

on:
  push:
    branches: [ main ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Azure Login
        uses: azure/login@v1
        with:
          creds: ${{ secrets.AZURE_CREDENTIALS }}
      
      - name: Build and push image
        run: |
          az acr build --registry aicsregistry \
            --image ai-customer-service:${{ github.sha }} \
            --file Dockerfile .
      
      - name: Deploy to Container App
        run: |
          az containerapp update \
            --name ai-cs-agent \
            --resource-group ai-cs-rg \
            --image aicsregistry.azurecr.io/ai-customer-service:${{ github.sha }}
```

---

## Monitoring

**View Logs:**
```powershell
# Container Apps
az containerapp logs show \
  --name ai-cs-agent \
  --resource-group ai-cs-rg \
  --follow

# App Service
az webapp log tail \
  --name ai-cs-agent \
  --resource-group ai-cs-rg
```

**Metrics Dashboard:**
- Portal: https://portal.azure.com
- Navigate to your Container App/App Service
- View Metrics, Logs, and Insights

---

## Troubleshooting

**App not starting:**
1. Check logs: `az containerapp logs show`
2. Verify environment variables
3. Check health endpoint

**High latency:**
1. Enable Application Insights
2. Review Azure OpenAI quota
3. Scale up replicas

**502/503 Errors:**
1. Check Azure OpenAI endpoint connectivity
2. Verify Azure Search is accessible
3. Review startup logs

---

## Quick Deploy Command

**Fastest deployment:**
```powershell
# One-command deploy to Container Apps
.\scripts\deploy_container_app.ps1

# Or to App Service
.\scripts\deploy_app_service.ps1
```

Your app will be live at a URL like:
- Container Apps: `https://ai-cs-agent.randomstring.eastus.azurecontainerapps.io`
- App Service: `https://ai-cs-agent-1234.azurewebsites.net`
