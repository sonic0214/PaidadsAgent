"""
Google Ads API Authentication Module

Handles OAuth 2.0 authentication flow and credential management.
"""

import os
import json
import logging
from typing import Optional, Dict, Any
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.ads.googleads.client import GoogleAdsClient

from .token_manager import TokenManager
from .credentials_store import CredentialsStore

logger = logging.getLogger(__name__)


class GoogleAdsAuthenticator:
    """
    Handles Google Ads API authentication with OAuth 2.0 flow
    """
    
    # Google Ads API scope
    SCOPES = ['https://www.googleapis.com/auth/adwords']
    
    def __init__(self, config_path: str = None):
        """
        Initialize authenticator
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.credentials_store = CredentialsStore()
        self.token_manager = TokenManager()
        
    def authenticate(self, client_secrets_path: str, customer_id: str) -> GoogleAdsClient:
        """
        Authenticate and return Google Ads client
        
        Args:
            client_secrets_path: Path to client secrets JSON file
            customer_id: Google Ads customer ID
            
        Returns:
            Authenticated GoogleAdsClient
        """
        try:
            # Try to load existing credentials
            credentials = self.token_manager.load_credentials(customer_id)
            
            if not credentials or not credentials.valid:
                if credentials and credentials.expired and credentials.refresh_token:
                    # Refresh expired credentials
                    logger.info("Refreshing expired credentials")
                    credentials.refresh(Request())
                    self.token_manager.save_credentials(credentials, customer_id)
                else:
                    # Run OAuth flow for new credentials
                    logger.info("Starting OAuth 2.0 authentication flow")
                    credentials = self._run_oauth_flow(client_secrets_path)
                    self.token_manager.save_credentials(credentials, customer_id)
            
            # Create Google Ads client
            client_config = {
                'developer_token': os.getenv('GOOGLE_ADS_DEVELOPER_TOKEN'),
                'refresh_token': credentials.refresh_token,
                'client_id': credentials.client_id,
                'client_secret': credentials.client_secret,
                'use_proto_plus': True,
            }
            
            client = GoogleAdsClient.load_from_dict(client_config)
            
            logger.info(f"Successfully authenticated for customer ID: {customer_id}")
            return client
            
        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            raise
    
    def _run_oauth_flow(self, client_secrets_path: str) -> Credentials:
        """
        Run OAuth 2.0 authentication flow
        
        Args:
            client_secrets_path: Path to client secrets file
            
        Returns:
            OAuth credentials
        """
        if not os.path.exists(client_secrets_path):
            raise FileNotFoundError(f"Client secrets file not found: {client_secrets_path}")
        
        flow = InstalledAppFlow.from_client_secrets_file(
            client_secrets_path, 
            self.SCOPES
        )
        
        # Run local server flow
        credentials = flow.run_local_server(port=8080)
        
        logger.info("OAuth authentication completed successfully")
        return credentials
    
    def validate_credentials(self, customer_id: str) -> bool:
        """
        Validate stored credentials
        
        Args:
            customer_id: Google Ads customer ID
            
        Returns:
            True if credentials are valid
        """
        try:
            credentials = self.token_manager.load_credentials(customer_id)
            return credentials is not None and credentials.valid
        except Exception as e:
            logger.error(f"Credential validation failed: {str(e)}")
            return False
    
    def revoke_credentials(self, customer_id: str) -> bool:
        """
        Revoke and delete stored credentials
        
        Args:
            customer_id: Google Ads customer ID
            
        Returns:
            True if successful
        """
        try:
            self.token_manager.delete_credentials(customer_id)
            logger.info(f"Credentials revoked for customer: {customer_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to revoke credentials: {str(e)}")
            return False
    
    def get_authenticated_client(self, customer_id: str) -> Optional[GoogleAdsClient]:
        """
        Get authenticated client if credentials exist
        
        Args:
            customer_id: Google Ads customer ID
            
        Returns:
            GoogleAdsClient or None
        """
        if not self.validate_credentials(customer_id):
            return None
        
        try:
            credentials = self.token_manager.load_credentials(customer_id)
            
            client_config = {
                'developer_token': os.getenv('GOOGLE_ADS_DEVELOPER_TOKEN'),
                'refresh_token': credentials.refresh_token,
                'client_id': credentials.client_id,
                'client_secret': credentials.client_secret,
                'use_proto_plus': True,
            }
            
            return GoogleAdsClient.load_from_dict(client_config)
            
        except Exception as e:
            logger.error(f"Failed to create client: {str(e)}")
            return None