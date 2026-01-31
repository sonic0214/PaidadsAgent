# Google Ads Automation Agent

An intelligent automation agent for Google Ads campaign management, featuring automated optimization, machine learning-based decision making, and comprehensive monitoring capabilities.

## Features

### 🔐 Authentication Module
- Secure Google Ads API credentials management
- OAuth 2.0 authentication flow
- Automatic token refresh and storage

### 📊 Data Collection Layer
- Real-time campaign performance metrics
- Ad group and keyword statistics
- Conversion tracking and attribution
- Robust error handling and rate limiting

### 🧠 Decision Engine
- Rule-based optimization algorithms
- Machine learning performance prediction
- Automated budget allocation and bid adjustments
- Creative optimization recommendations

### 🔄 Automated Workflow
- State machine for ad lifecycle management
- Comprehensive decision logging
- Hypothesis tracking and A/B testing
- Performance monitoring and alerts

### ⚙️ Configuration & Extensibility
- Flexible YAML configuration system
- Plugin architecture for custom strategies
- Multi-account and multi-campaign support

## Quick Start

### Installation

```bash
pip install -e .
```

### Configuration

1. Set up Google Ads API credentials:
```bash
cp config/credentials.example.yaml config/credentials.yaml
# Edit with your API credentials
```

2. Configure optimization settings:
```bash
cp config/optimization.example.yaml config/optimization.yaml
# Customize optimization rules
```

### Usage

```python
from google_ads_agent import GoogleAdsAgent

# Initialize agent
agent = GoogleAdsAgent("config/optimization.yaml")

# Run optimization cycle
agent.run_optimization_cycle()

# Start automated monitoring
agent.start_monitoring()
```

### Command Line Interface

```bash
# Run single optimization
google-ads-agent optimize --config config/optimization.yaml

# Start daemon mode
google-ads-agent daemon --config config/optimization.yaml

# Generate performance report
google-ads-agent report --campaigns 12345,67890
```

## Architecture

```
google_ads_agent/
├── auth/           # Authentication and credential management
├── data/           # Data collection and API interfaces
├── engine/         # Decision engine and ML models
├── workflow/       # Automated workflow and state management
├── config/         # Configuration management
├── monitoring/     # Logging and monitoring
└── plugins/        # Extensible plugin system
```

## Documentation

- [Authentication Setup](docs/authentication.md)
- [Configuration Guide](docs/configuration.md)
- [Plugin Development](docs/plugins.md)
- [API Reference](docs/api.md)

## License

MIT License - see LICENSE file for details.