#!/usr/bin/env python3
"""
Environment Setup Script

Sets up the Google Ads Agent environment and validates configuration.
"""

import os
import sys
from pathlib import Path
import argparse

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from google_ads_agent.config.manager import ConfigManager
from google_ads_agent.auth.credentials_store import CredentialsStore


def main():
    parser = argparse.ArgumentParser(description="Setup Google Ads Agent environment")
    parser.add_argument("--config-dir", default="config", help="Configuration directory")
    parser.add_argument("--create-dirs", action="store_true", help="Create necessary directories")
    parser.add_argument("--validate-config", action="store_true", help="Validate configuration")
    
    args = parser.parse_args()
    
    config_dir = Path(args.config_dir)
    
    print("🚀 Setting up Google Ads Agent environment...\n")
    
    # Create directories
    if args.create_dirs:
        directories = [
            config_dir,
            Path("logs"),
            Path("models"),
            Path("data"),
            Path("reports")
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            print(f"✅ Created directory: {directory}")
    
    # Create sample configurations if they don't exist
    config_files = [
        (config_dir / "optimization.example.yaml", "optimization configuration"),
        (config_dir / "credentials.example.yaml", "credentials configuration")
    ]
    
    for config_file, description in config_files:
        if not config_file.exists():
            # Create sample config
            if "optimization" in str(config_file):
                config_manager = ConfigManager(str(config_file))
                config_manager.create_sample_config()
                print(f"✅ Created sample {description}: {config_file}")
            elif "credentials" in str(config_file):
                credentials_store = CredentialsStore(config_dir)
                credentials_store.create_sample_config()
                print(f"✅ Created sample {description}: {config_file}")
    
    # Validate configuration if requested
    if args.validate_config:
        print("\n🔍 Validating configuration...")
        
        optimization_config = config_dir / "optimization.yaml"
        if optimization_config.exists():
            try:
                config_manager = ConfigManager(str(optimization_config))
                config = config_manager.load_config()
                
                errors = config_manager.get_validation_errors()
                if errors:
                    print("❌ Configuration validation errors:")
                    for error in errors:
                        print(f"  • {error}")
                else:
                    print("✅ Optimization configuration is valid")
                    
                # Check credentials
                if config_manager.validate_credentials():
                    print("✅ Credentials configuration is valid")
                else:
                    print("⚠️  Credentials need to be updated")
                    
            except Exception as e:
                print(f"❌ Error validating configuration: {str(e)}")
        else:
            print(f"⚠️  Configuration file not found: {optimization_config}")
    
    # Display next steps
    print("\n📝 Next steps:")
    print("1. Copy config/optimization.example.yaml to config/optimization.yaml")
    print("2. Copy config/credentials.example.yaml to config/credentials.yaml") 
    print("3. Update credentials.yaml with your Google Ads API credentials")
    print("4. Customize optimization settings in optimization.yaml")
    print("5. Run: python -m google_ads_agent.cli status")
    
    print("\n🔗 Helpful links:")
    print("• Google Ads API documentation: https://developers.google.com/google-ads/api")
    print("• Developer token: https://developers.google.com/google-ads/api/docs/first-call/dev-token")
    print("• OAuth credentials: https://console.cloud.google.com/apis/credentials")
    
    print("\n✅ Environment setup complete!")


if __name__ == "__main__":
    main()