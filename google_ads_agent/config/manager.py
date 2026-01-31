"""
Configuration Manager

Handles loading and validation of YAML configuration files.
"""

import logging
import os
from typing import Dict, Any, Optional
from pathlib import Path
import yaml
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ValidationRule:
    """Configuration validation rule"""
    path: str
    required: bool = True
    data_type: type = str
    default: Any = None
    choices: Optional[list] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None


class ConfigManager:
    """
    Configuration manager for Google Ads Agent
    """
    
    VALIDATION_RULES = [
        # Authentication settings
        ValidationRule("credentials.google_ads.developer_token", required=True),
        ValidationRule("credentials.google_ads.customer_id", required=True),
        
        # Optimization settings
        ValidationRule("optimization.rules.enabled", required=False, data_type=bool, default=True),
        ValidationRule("optimization.ml.enabled", required=False, data_type=bool, default=True),
        ValidationRule("optimization.min_confidence", required=False, data_type=float, default=0.6, min_value=0.0, max_value=1.0),
        ValidationRule("optimization.risk_tolerance", required=False, choices=["low", "medium", "high"], default="medium"),
        
        # Rate limiting
        ValidationRule("api.rate_limit.requests_per_minute", required=False, data_type=int, default=10000),
        ValidationRule("api.rate_limit.requests_per_hour", required=False, data_type=int, default=1000000),
        
        # Logging
        ValidationRule("logging.level", required=False, choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO"),
        ValidationRule("logging.structured.enabled", required=False, data_type=bool, default=True),
        
        # Monitoring
        ValidationRule("monitoring.interval_hours", required=False, data_type=int, default=6, min_value=1, max_value=168),
        ValidationRule("monitoring.auto_execute", required=False, data_type=bool, default=False),
    ]
    
    def __init__(self, config_path: str):
        """
        Initialize configuration manager
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = Path(config_path)
        self.config = {}
        self.validation_errors = []
        
    def load_config(self) -> Dict[str, Any]:
        """
        Load and validate configuration from file
        
        Returns:
            Configuration dictionary
        """
        try:
            # Load YAML configuration
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    self.config = yaml.safe_load(f) or {}
                logger.info(f"Configuration loaded from {self.config_path}")
            else:
                logger.warning(f"Configuration file not found: {self.config_path}")
                self.config = {}
            
            # Apply defaults and validate
            self._apply_defaults()
            self._validate_config()
            
            if self.validation_errors:
                error_msg = "Configuration validation errors:\n" + "\n".join(self.validation_errors)
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            return self.config
            
        except yaml.YAMLError as e:
            error_msg = f"Error parsing YAML configuration: {str(e)}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        except Exception as e:
            error_msg = f"Error loading configuration: {str(e)}"
            logger.error(error_msg)
            raise
    
    def save_config(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """
        Save configuration to file
        
        Args:
            config: Configuration to save (uses current if None)
            
        Returns:
            True if saved successfully
        """
        try:
            config_to_save = config or self.config
            
            # Ensure directory exists
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save to YAML file
            with open(self.config_path, 'w') as f:
                yaml.safe_dump(config_to_save, f, default_flow_style=False, sort_keys=False)
            
            logger.info(f"Configuration saved to {self.config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving configuration: {str(e)}")
            return False
    
    def create_sample_config(self) -> bool:
        """
        Create a sample configuration file with all options
        
        Returns:
            True if created successfully
        """
        try:
            sample_config = {
                'credentials': {
                    'google_ads': {
                        'developer_token': 'YOUR_DEVELOPER_TOKEN_HERE',
                        'customer_id': 'YOUR_CUSTOMER_ID_HERE',
                        'manager_customer_id': 'YOUR_MANAGER_CUSTOMER_ID_HERE',  # Optional
                    }
                },
                
                'optimization': {
                    'enabled': True,
                    'min_confidence': 0.6,
                    'risk_tolerance': 'medium',  # low, medium, high
                    
                    'rules': {
                        'enabled': True,
                        'custom_rules': [
                            # Example custom rule
                            {
                                'name': 'pause_high_cost_keywords',
                                'description': 'Pause keywords with high cost and no conversions',
                                'entity_type': 'keyword',
                                'conditions': [
                                    {
                                        'field': 'metrics.cost',
                                        'condition': 'gt',
                                        'value': 100
                                    },
                                    {
                                        'field': 'metrics.conversions',
                                        'condition': 'eq',
                                        'value': 0
                                    }
                                ],
                                'actions': [
                                    {
                                        'action_type': 'pause_keyword',
                                        'confidence': 0.9
                                    }
                                ],
                                'priority': 1,
                                'enabled': True
                            }
                        ]
                    },
                    
                    'ml': {
                        'enabled': True,
                        'model_dir': 'models',
                        'retrain_frequency_days': 7,
                        'min_training_samples': 100
                    },
                    
                    'decision_matrix': {
                        'weights': {
                            'rule_based': 0.6,
                            'ml_prediction': 0.3,
                            'historical_performance': 0.1
                        },
                        'confidence_thresholds': {
                            'high': 0.8,
                            'medium': 0.6,
                            'low': 0.4
                        },
                        'risk_tolerance': 'medium'
                    }
                },
                
                'api': {
                    'rate_limit': {
                        'requests_per_minute': 10000,
                        'requests_per_hour': 1000000,
                        'burst_size': 100,
                        'backoff_multiplier': 2.0,
                        'max_backoff_seconds': 60
                    },
                    'timeout_seconds': 30,
                    'retry_attempts': 3
                },
                
                'data_collection': {
                    'default_date_range_days': 30,
                    'max_concurrent_requests': 5,
                    'cache_ttl_seconds': 300
                },
                
                'monitoring': {
                    'interval_hours': 6,
                    'auto_execute': False,
                    'max_concurrent_optimizations': 3,
                    
                    'alerts': {
                        'enabled': True,
                        'email_recipients': ['admin@example.com'],
                        'slack_webhook': 'https://hooks.slack.com/...',
                        
                        'thresholds': {
                            'error_rate_percent': 5,
                            'decision_confidence_drop': 0.2,
                            'api_rate_limit_hit': True
                        }
                    }
                },
                
                'logging': {
                    'level': 'INFO',
                    'file_path': 'logs/google_ads_agent.log',
                    'max_file_size_mb': 100,
                    'backup_count': 5,
                    
                    'structured': {
                        'enabled': True,
                        'format': 'json',
                        'include_stack_trace': True
                    },
                    
                    'metrics': {
                        'enabled': True,
                        'prometheus_port': 8090,
                        'push_gateway_url': None
                    }
                },
                
                'security': {
                    'encrypt_tokens': True,
                    'token_rotation_days': 30,
                    'audit_log_enabled': True
                }
            }
            
            # Save sample config with .example extension
            sample_path = self.config_path.with_suffix('.example.yaml')
            
            with open(sample_path, 'w') as f:
                yaml.safe_dump(sample_config, f, default_flow_style=False, sort_keys=False)
            
            logger.info(f"Sample configuration created: {sample_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating sample configuration: {str(e)}")
            return False
    
    def _apply_defaults(self):
        """Apply default values for missing configuration options"""
        for rule in self.VALIDATION_RULES:
            if rule.default is not None:
                current_value = self._get_nested_value(self.config, rule.path)
                if current_value is None:
                    self._set_nested_value(self.config, rule.path, rule.default)
    
    def _validate_config(self):
        """Validate configuration against rules"""
        self.validation_errors = []
        
        for rule in self.VALIDATION_RULES:
            try:
                self._validate_rule(rule)
            except Exception as e:
                error_msg = f"Validation error for {rule.path}: {str(e)}"
                self.validation_errors.append(error_msg)
    
    def _validate_rule(self, rule: ValidationRule):
        """Validate a single configuration rule"""
        value = self._get_nested_value(self.config, rule.path)
        
        # Check if required
        if rule.required and value is None:
            raise ValueError(f"Required configuration missing: {rule.path}")
        
        # Skip further validation if value is None and not required
        if value is None:
            return
        
        # Check data type
        if rule.data_type and not isinstance(value, rule.data_type):
            raise ValueError(f"Expected {rule.data_type.__name__}, got {type(value).__name__}")
        
        # Check choices
        if rule.choices and value not in rule.choices:
            raise ValueError(f"Value must be one of {rule.choices}, got: {value}")
        
        # Check numeric ranges
        if rule.min_value is not None and isinstance(value, (int, float)) and value < rule.min_value:
            raise ValueError(f"Value must be >= {rule.min_value}, got: {value}")
        
        if rule.max_value is not None and isinstance(value, (int, float)) and value > rule.max_value:
            raise ValueError(f"Value must be <= {rule.max_value}, got: {value}")
    
    def _get_nested_value(self, config: Dict[str, Any], path: str) -> Any:
        """Get nested configuration value using dot notation"""
        try:
            keys = path.split('.')
            value = config
            
            for key in keys:
                if isinstance(value, dict):
                    value = value.get(key)
                else:
                    return None
            
            return value
            
        except Exception:
            return None
    
    def _set_nested_value(self, config: Dict[str, Any], path: str, value: Any):
        """Set nested configuration value using dot notation"""
        keys = path.split('.')
        current = config
        
        # Navigate to the parent dictionary
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        # Set the final value
        current[keys[-1]] = value
    
    def get_config_value(self, path: str, default: Any = None) -> Any:
        """
        Get configuration value with dot notation
        
        Args:
            path: Configuration path (e.g., 'optimization.min_confidence')
            default: Default value if not found
            
        Returns:
            Configuration value
        """
        value = self._get_nested_value(self.config, path)
        return value if value is not None else default
    
    def set_config_value(self, path: str, value: Any) -> bool:
        """
        Set configuration value with dot notation
        
        Args:
            path: Configuration path
            value: Value to set
            
        Returns:
            True if set successfully
        """
        try:
            self._set_nested_value(self.config, path, value)
            return True
        except Exception as e:
            logger.error(f"Error setting config value {path}: {str(e)}")
            return False
    
    def validate_credentials(self) -> bool:
        """
        Validate that all required credentials are present
        
        Returns:
            True if credentials are valid
        """
        try:
            required_creds = [
                'credentials.google_ads.developer_token',
                'credentials.google_ads.customer_id'
            ]
            
            for cred_path in required_creds:
                value = self._get_nested_value(self.config, cred_path)
                if not value or value.startswith('YOUR_'):
                    logger.error(f"Missing or placeholder credential: {cred_path}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating credentials: {str(e)}")
            return False
    
    def get_validation_errors(self) -> List[str]:
        """Get list of validation errors"""
        return self.validation_errors.copy()
    
    def reload_config(self) -> bool:
        """
        Reload configuration from file
        
        Returns:
            True if reloaded successfully
        """
        try:
            self.config = {}
            self.validation_errors = []
            self.load_config()
            logger.info("Configuration reloaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error reloading configuration: {str(e)}")
            return False