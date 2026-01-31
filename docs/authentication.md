# Authentication Setup

This guide walks you through setting up authentication for the Google Ads Automation Agent.

## Prerequisites

1. **Google Ads Account**: You need access to a Google Ads account
2. **Google Ads API Access**: Apply for Google Ads API access
3. **Google Cloud Project**: Create a project in Google Cloud Console

## Step 1: Get Google Ads API Access

1. Apply for Google Ads API access at: https://developers.google.com/google-ads/api/docs/first-call/overview
2. Wait for approval (this can take several days)

## Step 2: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Ads API:
   - Go to "APIs & Services" > "Library"
   - Search for "Google Ads API"
   - Click "Enable"

## Step 3: Get Developer Token

1. Sign in to your Google Ads account
2. Go to "Tools & Settings" > "API Center"
3. Apply for a developer token
4. Copy the developer token when approved

## Step 4: Create OAuth Credentials

1. In Google Cloud Console, go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. Choose "Desktop application" as application type
4. Name your OAuth client
5. Download the JSON file
6. Save as `config/client_secrets.json`

## Step 5: Configure Credentials

1. Copy the example credentials file:
   ```bash
   cp config/credentials.example.yaml config/credentials.yaml
   ```

2. Update `config/credentials.yaml` with your values:
   ```yaml
   google_ads:
     developer_token: "YOUR_DEVELOPER_TOKEN"
     customer_id: "YOUR_CUSTOMER_ID"
     manager_customer_id: "YOUR_MANAGER_ID"  # Optional
   ```

## Step 6: Test Authentication

Run the authentication test:

```bash
python scripts/test_authentication.py
```

Or use the CLI:

```bash
google-ads-agent status
```

## Security Best Practices

1. **Never commit credentials**: Add `config/credentials.yaml` and `config/client_secrets.json` to `.gitignore`

2. **Use environment variables**: For production, set credentials as environment variables:
   ```bash
   export GOOGLE_ADS_DEVELOPER_TOKEN="your_token"
   export GOOGLE_ADS_CUSTOMER_ID="your_customer_id"
   ```

3. **Rotate tokens regularly**: The agent supports automatic token rotation

4. **Encrypt stored tokens**: Enable token encryption in configuration:
   ```yaml
   security:
     encrypt_tokens: true
   ```

## Troubleshooting

### Common Issues

**"Invalid developer token"**
- Ensure your developer token is approved
- Check that you're using the correct Google account

**"Customer not found"**
- Verify your customer ID is correct (10 digits, no dashes)
- Ensure you have access to the customer account

**"OAuth error"**
- Check that OAuth credentials are correctly configured
- Ensure redirect URI is set to `http://localhost:8080`

**"Insufficient permissions"**
- Verify you have admin access to the Google Ads account
- Check that the customer ID has API access enabled

### Debug Mode

Enable debug logging for authentication issues:

```yaml
logging:
  level: "DEBUG"
```

### Test Connection

Test your connection with minimal code:

```python
from google_ads_agent.auth.authenticator import GoogleAdsAuthenticator

authenticator = GoogleAdsAuthenticator()
client = authenticator.authenticate("config/client_secrets.json", "YOUR_CUSTOMER_ID")
print("Authentication successful!")
```

## MCC (Manager) Accounts

If you're using a Manager (MCC) account:

1. Set `manager_customer_id` in credentials
2. Use the child account ID as `customer_id`
3. Ensure the manager account has API access

Example configuration:
```yaml
google_ads:
  developer_token: "YOUR_TOKEN"
  customer_id: "1234567890"        # Child account
  manager_customer_id: "9876543210"  # Manager account
```

## Next Steps

Once authentication is set up:
1. [Configure optimization settings](configuration.md)
2. [Run your first optimization](../notebooks/getting_started.ipynb)
3. [Set up monitoring](monitoring.md)