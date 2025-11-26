# Security Guidelines

## Before Uploading to GitHub

### ✅ Files That Are SAFE to Commit:
- ✓ `.env.example` - Template with placeholder values
- ✓ `README.md` - Documentation
- ✓ Source code files (`.py`, `.js`, `.tsx`, etc.)
- ✓ `requirements.txt` - Python dependencies
- ✓ `Dockerfile` - Container configuration
- ✓ `.gitignore` - Git exclusion rules
- ✓ Scripts in `scripts/` folder (deployment automation)

### ❌ Files That Should NEVER Be Committed:
- ✗ `.env` - Contains real API keys and secrets
- ✗ `ai_cs_agent.db` - Local database with user data
- ✗ `venv/` - Virtual environment
- ✗ `__pycache__/` - Python cache files
- ✗ `*.key`, `*.pem`, `*.pfx` - Certificate/key files
- ✗ Any file with actual credentials or tokens

## Current Security Status

### Protected Credentials (in .env - NOT committed):
1. **Azure OpenAI API Key**: Stored in `.env` file
   - Used for GPT-4 and embedding models
   - Regenerate if exposed: `az cognitiveservices account keys regenerate --name <openai-name> --resource-group <rg-name> --key-name key1`

2. **Azure AI Search API Key**: Stored in `.env` file
   - Used for knowledge base access
   - Regenerate if exposed: Azure Portal → Search Service → Keys → Regenerate

3. **SECRET_KEY**: Stored in `.env` file
   - Used for JWT token signing
   - Generate new: `python -c "import secrets; print(secrets.token_urlsafe(32))"`

4. **Container App URL**: Your deployed application URL
   - This is public-facing and can be documented

## Security Best Practices

### For GitHub Repository:
1. **Never commit `.env` files** - Already in `.gitignore` ✓
2. **Use `.env.example` with placeholders** - Already set up ✓
3. **Review before every commit**: `git status` and `git diff --cached`
4. **Enable branch protection** on GitHub (main branch)
5. **Use GitHub Secrets** for CI/CD pipelines

### For Azure Resources:
1. **Use Managed Identity** where possible (already configured for Container App)
2. **Rotate keys regularly** (quarterly recommended)
3. **Use Azure Key Vault** for production secrets (consider implementing)
4. **Enable Azure AD authentication** instead of API keys when possible
5. **Restrict network access** with Virtual Networks and Private Endpoints

### For Application:
1. **Environment Variables**: Never hardcode secrets in code
2. **API Keys**: Store in Azure Key Vault or Container App secrets
3. **Database**: Use connection strings with limited permissions
4. **HTTPS Only**: Enforce TLS/SSL for all communications
5. **JWT Tokens**: Use strong secret keys and short expiration times

## If Credentials Are Accidentally Exposed

### Immediate Actions:
1. **Revoke/Regenerate compromised credentials immediately**
2. **Remove from git history** (if already committed):
   ```bash
   # WARNING: This rewrites git history
   git filter-branch --force --index-filter \
     "git rm --cached --ignore-unmatch .env" \
     --prune-empty --tag-name-filter cat -- --all
   ```
3. **Force push to remote** (notify team first):
   ```bash
   git push origin --force --all
   ```

### Azure-Specific Recovery:
```powershell
# Regenerate Azure OpenAI Key
az cognitiveservices account keys regenerate --name ai-cs-openai --resource-group ai-cs-rg --key-name key1

# Regenerate Azure Search Admin Key
az search admin-key renew --service-name ai-cs-search-9121 --resource-group ai-cs-rg --key-type primary

# Update Container App with new keys
az containerapp update --name ai-cs-agent --resource-group ai-cs-rg \
  --set-env-vars AZURE_OPENAI_API_KEY=<new-key> AZURE_SEARCH_API_KEY=<new-key>
```

### Pre-Commit Checklist

Before running `git push`, verify:
- [ ] `.env` file is NOT staged (`git status` shows it as untracked/ignored)
- [ ] No API keys in code files (search for actual key values)
- [ ] `.env.example` only has placeholders
- [ ] Database files are excluded (`.db`, `.sqlite`)
- [ ] No sensitive logs or credentials in committed files
- [ ] `requirements.txt` doesn't contain private packages with credentials

## Using Azure Key Vault (Recommended for Production)

For enhanced security, migrate secrets to Azure Key Vault:

```powershell
# Create Key Vault
az keyvault create --name ai-cs-keyvault --resource-group ai-cs-rg --location eastus

# Store secrets
az keyvault secret set --vault-name ai-cs-keyvault --name "openai-api-key" --value "<key>"
az keyvault secret set --vault-name ai-cs-keyvault --name "search-api-key" --value "<key>"

# Grant Container App access
az keyvault set-policy --name ai-cs-keyvault \
  --object-id <container-app-identity-id> \
  --secret-permissions get list
```

Then reference in Container App:
```bash
az containerapp update --name ai-cs-agent --resource-group ai-cs-rg \
  --set-env-vars AZURE_OPENAI_API_KEY=secretref:openai-api-key
```

## GitHub Repository Settings

After uploading, configure in GitHub:

1. **Settings → Secrets and Variables → Actions**
   - Add secrets for CI/CD workflows
   - Example: `AZURE_CREDENTIALS`, `ACR_PASSWORD`

2. **Settings → Branches → Branch Protection Rules**
   - Enable "Require pull request reviews before merging"
   - Enable "Require status checks to pass"

3. **Settings → Security → Code Scanning**
   - Enable Dependabot alerts
   - Enable secret scanning (detects accidentally committed secrets)

## Contact

If you suspect a security issue or credential exposure:
1. Immediately regenerate affected credentials
2. Update all services using those credentials
3. Review git history for any traces
4. Document the incident and response

---

**Last Updated**: November 26, 2025  
**Security Review**: Before initial GitHub upload
