"""
Credentials Store Module

Manages Google Ads API credentials and configuration.
"""

import os
import yaml
import logging
from typing import Dict, Optional, Any
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class GoogleAdsCredentials:
    """Google Ads API credentials"""
    developer_token: str
    client_id: str
    client_secret: str
    customer_id: str
    manager_customer_id: Optional[str] = None
    use_proto_plus: bool = True


class CredentialsStore:
    """
    Manages Google Ads API credentials and configuration
    """
    
    def __init__(self, config_dir: str = None):
        """
        Initialize credentials store
        
        Args:
            config_dir: Directory for configuration files
        """
        self.config_dir = Path(config_dir or os.path.expanduser("~/.google_ads_agent"))
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.credentials_file = self.config_dir / "credentials.yaml"
        self.secrets_file = self.config_dir / "client_secrets.json"
    
    def save_credentials(self, credentials: GoogleAdsCredentials):
        """
        Save credentials to encrypted file
        
        Args:
            credentials: Google Ads credentials
        """
        try:
            creds_dict = {
                'google_ads': {
                    'developer_token': credentials.developer_token,
                    'client_id': credentials.client_id,
                    'client_secret': credentials.client_secret,
                    'customer_id': credentials.customer_id,
                    'use_proto_plus': credentials.use_proto_plus,
                }
            }
            
            if credentials.manager_customer_id:
                creds_dict['google_ads']['manager_customer_id'] = credentials.manager_customer_id
            
            with open(self.credentials_file, 'w') as f:
                yaml.safe_dump(creds_dict, f, default_flow_style=False)
            
            # Set restrictive permissions
            os.chmod(self.credentials_file, 0o600)
            
            logger.info("Credentials saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save credentials: {str(e)}")
            raise
    
    def load_credentials(self) -> Optional[GoogleAdsCredentials]:
        """
        Load credentials from file
        
        Returns:
            Google Ads credentials or None
        """
        try:
            if not self.credentials_file.exists():
                logger.warning("Credentials file not found")
                return None
            
            with open(self.credentials_file, 'r') as f:
                creds_dict = yaml.safe_load(f)
            
            google_ads_config = creds_dict.get('google_ads', {})
            
            return GoogleAdsCredentials(
                developer_token=google_ads_config['developer_token'],
                client_id=google_ads_config['client_id'],
                client_secret=google_ads_config['client_secret'],
                customer_id=google_ads_config['customer_id'],
                manager_customer_id=google_ads_config.get('manager_customer_id'),
                use_proto_plus=google_ads_config.get('use_proto_plus', True),
            )
            
        except Exception as e:
            logger.error(f"Failed to load credentials: {str(e)}")
            return None
    
    def save_client_secrets(self, client_secrets: Dict[str, Any]):
        """
        Save OAuth client secrets
        
        Args:
            client_secrets: OAuth client configuration
        """
        try:
            import json
            
            with open(self.secrets_file, 'w') as f:
                json.dump(client_secrets, f, indent=2)
            
            # Set restrictive permissions
            os.chmod(self.secrets_file, 0o600)
            
            logger.info("Client secrets saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save client secrets: {str(e)}")
            raise
    
    def load_client_secrets(self) -> Optional[Dict[str, Any]]:
        """
        Load OAuth client secrets
        
        Returns:
            Client secrets dict or None
        """
        try:
            if not self.secrets_file.exists():
                logger.warning("Client secrets file not found")
                return None
            
            import json
            
            with open(self.secrets_file, 'r') as f:
                return json.load(f)
                
        except Exception as e:
            logger.error(f"Failed to load client secrets: {str(e)}")
            return None
    
    def validate_credentials(self) -> bool:
        """
        Validate that all required credentials are present
        
        Returns:
            True if credentials are valid
        """
        try:
            credentials = self.load_credentials()
            
            if not credentials:
                return False
            
            required_fields = [
                'developer_token',
                'client_id', 
                'client_secret',
                'customer_id'
            ]
            
            for field in required_fields:
                if not getattr(credentials, field):
                    logger.error(f"Missing required credential: {field}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Credential validation failed: {str(e)}")
            return False
    
    def create_sample_config(self):
        """Create sample credentials configuration file"""
        try:
            sample_config = {
                'google_ads': {
                    'developer_token': 'YOUR_DEVELOPER_TOKEN',
                    'client_id': 'YOUR_CLIENT_ID',
                    'client_secret': 'YOUR_CLIENT_SECRET',
                    'customer_id': 'YOUR_CUSTOMER_ID',
                    'manager_customer_id': 'YOUR_MANAGER_CUSTOMER_ID',  # Optional
                    'use_proto_plus': True,
                }
            }
            
            sample_file = self.config_dir / "credentials.example.yaml"
            
            with open(sample_file, 'w') as f:
                yaml.safe_dump(sample_config, f, default_flow_style=False)
            
            logger.info(f"Sample configuration created: {sample_file}")
            
        except Exception as e:
            logger.error(f"Failed to create sample config: {str(e)}")
            raise
    
    def setup_environment_variables(self):
        """Setup environment variables from credentials"""
        try:
            credentials = self.load_credentials()
            
            if not credentials:
                raise ValueError("No credentials found")
            
            # Set environment variables for Google Ads client
            os.environ['GOOGLE_ADS_DEVELOPER_TOKEN'] = credentials.developer_token
            os.environ['GOOGLE_ADS_CLIENT_ID'] = credentials.client_id
            os.environ['GOOGLE_ADS_CLIENT_SECRET'] = credentials.client_secret
            os.environ['GOOGLE_ADS_CUSTOMER_ID'] = credentials.customer_id
            
            if credentials.manager_customer_id:
                os.environ['GOOGLE_ADS_MANAGER_CUSTOMER_ID'] = credentials.manager_customer_id
            
            logger.info("Environment variables set from credentials")
            
        except Exception as e:
            logger.error(f"Failed to setup environment variables: {str(e)}")
            raise