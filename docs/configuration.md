# Configuration Guide

This guide explains how to configure the Google Ads Automation Agent for your specific needs.

## Configuration Files

The agent uses two main configuration files:

1. **`config/optimization.yaml`** - Main configuration settings
2. **`config/credentials.yaml`** - API credentials (keep secure)

## Creating Configuration

Generate sample configurations:

```bash
# Create sample optimization config
google-ads-agent init

# Or manually copy examples
cp config/optimization.example.yaml config/optimization.yaml
cp config/credentials.example.yaml config/credentials.yaml
```

## Main Configuration Sections

### 1. Optimization Settings

```yaml
optimization:
  enabled: true
  min_confidence: 0.6  # Minimum confidence for executing decisions
  risk_tolerance: "medium"  # low, medium, high
```

**Options:**
- `enabled`: Enable/disable optimization engine
- `min_confidence`: Minimum confidence threshold (0.0-1.0)
- `risk_tolerance`: Controls how aggressive optimizations are

### 2. Rule Engine

```yaml
optimization:
  rules:
    enabled: true
    custom_rules:
      - name: "pause_high_cost_keywords"
        description: "Pause keywords with high cost and no conversions"
        entity_type: "keyword"
        conditions:
          - field: "metrics.cost"
            condition: "gt"
            value: 100
          - field: "metrics.conversions"
            condition: "eq"
            value: 0
        actions:
          - action_type: "pause_keyword"
            confidence: 0.9
        priority: 1
        enabled: true
```

**Custom Rule Structure:**
- `entity_type`: "campaign", "ad_group", or "keyword"
- `conditions`: List of conditions (all must be met)
- `actions`: Actions to take when conditions are met
- `priority`: 1 (highest) to 5 (lowest)

**Available Conditions:**
- `gt`: Greater than
- `lt`: Less than
- `gte`: Greater than or equal
- `lte`: Less than or equal
- `eq`: Equal
- `ne`: Not equal
- `contains`: String contains
- `regex`: Regular expression match

**Available Actions:**
- `pause_campaign`, `enable_campaign`
- `pause_ad_group`, `enable_ad_group`
- `pause_keyword`, `enable_keyword`
- `increase_bid`, `decrease_bid`
- `increase_budget`, `decrease_budget`

### 3. Machine Learning

```yaml
optimization:
  ml:
    enabled: true
    model_dir: "models"
    retrain_frequency_days: 7
    min_training_samples: 100
```

**Options:**
- `enabled`: Enable ML predictions
- `model_dir`: Directory to store trained models
- `retrain_frequency_days`: How often to retrain models
- `min_training_samples`: Minimum data points needed for training

### 4. Decision Matrix

```yaml
optimization:
  decision_matrix:
    weights:
      rule_based: 0.6
      ml_prediction: 0.3
      historical_performance: 0.1
    confidence_thresholds:
      high: 0.8
      medium: 0.6
      low: 0.4
    risk_tolerance: "medium"
```

**Weights** determine how much influence each factor has on final decisions.

### 5. API Configuration

```yaml
api:
  rate_limit:
    requests_per_minute: 10000
    requests_per_hour: 1000000
    burst_size: 100
    backoff_multiplier: 2.0
    max_backoff_seconds: 60
  timeout_seconds: 30
  retry_attempts: 3
```

### 6. Monitoring & Automation

```yaml
monitoring:
  interval_hours: 6
  auto_execute: false  # Set to true for automatic execution
  max_concurrent_optimizations: 3
  
  alerts:
    enabled: true
    email_recipients:
      - "admin@your-company.com"
    thresholds:
      error_rate_percent: 5
      decision_confidence_drop: 0.2
```

### 7. Logging

```yaml
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  file_path: "logs/google_ads_agent.log"
  
  structured:
    enabled: true
    format: "json"
    
  metrics:
    enabled: true
    prometheus_port: 8090
```

## Advanced Configuration

### Custom Optimization Rules

Create sophisticated rules for your specific needs:

```yaml
custom_rules:
  - name: "brand_keyword_optimization"
    description: "Increase bids for high-performing brand keywords"
    entity_type: "keyword"
    conditions:
      - field: "keyword_text"
        condition: "contains"
        value: "your_brand"
      - field: "metrics.conversion_rate"
        condition: "gt"
        value: 0.05
      - field: "search_impression_share"
        condition: "lt"
        value: 0.9
    actions:
      - action_type: "increase_bid"
        parameters:
          multiplier: 1.2
        confidence: 0.8
    priority: 2
```

### Environment-Specific Configs

Use different configs for different environments:

```bash
# Development
google-ads-agent optimize --config config/dev.yaml

# Production  
google-ads-agent optimize --config config/prod.yaml
```

### Configuration Validation

The agent validates your configuration on startup. Check for issues:

```bash
google-ads-agent status
```

Common validation errors:
- Missing required fields
- Invalid data types
- Out of range values
- Invalid choices

### Dynamic Configuration

Update configuration without restarting:

```bash
# Get current value
google-ads-agent config-get optimization.min_confidence

# Set new value
google-ads-agent config-set optimization.min_confidence 0.7
```

## Security Considerations

### Credential Security

1. **Never commit credentials to version control**
2. **Use environment variables in production**
3. **Enable credential encryption**
4. **Rotate tokens regularly**

### Production Security

```yaml
security:
  encrypt_tokens: true
  token_rotation_days: 30
  audit_log_enabled: true
```

### Access Control

Limit who can modify configurations:

```bash
# Set restrictive permissions
chmod 600 config/credentials.yaml
chmod 644 config/optimization.yaml
```

## Configuration Templates

### Conservative Setup (Low Risk)

```yaml
optimization:
  min_confidence: 0.8
  risk_tolerance: "low"
  decision_matrix:
    weights:
      rule_based: 0.8
      ml_prediction: 0.2
      historical_performance: 0.0
```

### Aggressive Setup (High Risk)

```yaml
optimization:
  min_confidence: 0.5
  risk_tolerance: "high"
  decision_matrix:
    weights:
      rule_based: 0.4
      ml_prediction: 0.5
      historical_performance: 0.1
monitoring:
  auto_execute: true
```

### Monitoring Only

```yaml
optimization:
  enabled: false  # Only collect data and generate reports
monitoring:
  auto_execute: false
```

## Troubleshooting Configuration

### Validation Errors

Check configuration validity:

```python
from google_ads_agent.config.manager import ConfigManager

config_manager = ConfigManager("config/optimization.yaml")
errors = config_manager.get_validation_errors()
for error in errors:
    print(error)
```

### Debug Mode

Enable debug logging to see configuration loading:

```yaml
logging:
  level: "DEBUG"
```

### Reset Configuration

Start fresh with default settings:

```bash
# Backup current config
cp config/optimization.yaml config/optimization.backup.yaml

# Create new sample
google-ads-agent init --force
```

## Best Practices

1. **Start Conservative**: Begin with high confidence thresholds and low risk tolerance
2. **Test Rules**: Validate custom rules with `auto_execute: false` first
3. **Monitor Performance**: Set up alerts and regular reports
4. **Version Control**: Track configuration changes (except credentials)
5. **Environment Separation**: Use different configs for dev/prod
6. **Regular Reviews**: Periodically review and update optimization rules

## Next Steps

- [Set up authentication](authentication.md)
- [Explore the getting started notebook](../notebooks/getting_started.ipynb)
- [Learn about plugin development](plugins.md)