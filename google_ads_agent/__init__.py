"""
Google Ads Automation Agent

An intelligent automation system for Google Ads campaign management.
"""

__version__ = "1.0.0"
__author__ = "AI Assistant"

from .agent import GoogleAdsAgent
from .config.manager import ConfigManager
from .auth.authenticator import GoogleAdsAuthenticator

__all__ = [
    "GoogleAdsAgent",
    "ConfigManager", 
    "GoogleAdsAuthenticator",
]