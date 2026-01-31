"""
Structured Logging Module

Provides comprehensive logging and monitoring capabilities.
"""

import logging
import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime
import structlog
from pathlib import Path

logger = logging.getLogger(__name__)


class StructuredLogger:
    """
    Structured logger for Google Ads Agent operations
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize structured logger
        
        Args:
            config: Logging configuration
        """
        self.config = config
        self.enabled = config.get('structured', {}).get('enabled', True)
        
        if self.enabled:
            self._setup_structured_logging()
        
        # Event counters
        self.event_counters = {
            'optimization_starts': 0,
            'optimization_completions': 0,
            'optimization_errors': 0,
            'decisions_generated': 0,
            'decisions_executed': 0,
            'api_calls': 0,
            'api_errors': 0
        }
        
        logger.info("Structured logger initialized")
    
    def _setup_structured_logging(self):
        """Setup structured logging with structlog"""
        try:
            # Configure structlog
            structlog.configure(
                processors=[
                    structlog.stdlib.filter_by_level,
                    structlog.stdlib.add_logger_name,
                    structlog.stdlib.add_log_level,
                    structlog.stdlib.PositionalArgumentsFormatter(),
                    structlog.processors.TimeStamper(fmt="iso"),
                    structlog.processors.StackInfoRenderer(),
                    structlog.processors.format_exc_info,
                    structlog.processors.UnicodeDecoder(),
                    structlog.processors.JSONRenderer()
                ],
                context_class=dict,
                logger_factory=structlog.stdlib.LoggerFactory(),
                wrapper_class=structlog.stdlib.BoundLogger,
                cache_logger_on_first_use=True,
            )
            
            self.struct_logger = structlog.get_logger("google_ads_agent")
            
        except Exception as e:
            logger.warning(f"Failed to setup structured logging: {str(e)}")
            self.enabled = False
    
    def log_optimization_start(
        self, 
        customer_id: str, 
        campaign_ids: Optional[List[str]] = None,
        optimization_type: str = "full"
    ):
        """Log optimization cycle start"""
        try:
            if not self.enabled:
                return
            
            self.event_counters['optimization_starts'] += 1
            
            self.struct_logger.info(
                "optimization_cycle_started",
                customer_id=customer_id,
                campaign_ids=campaign_ids,
                optimization_type=optimization_type,
                event_id=self.event_counters['optimization_starts'],
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging optimization start: {str(e)}")
    
    def log_optimization_complete(
        self, 
        customer_id: str, 
        results: Dict[str, Any]
    ):
        """Log optimization cycle completion"""
        try:
            if not self.enabled:
                return
            
            self.event_counters['optimization_completions'] += 1
            self.event_counters['decisions_generated'] += results.get(
                'optimization_summary', {}
            ).get('total_decisions', 0)
            
            self.struct_logger.info(
                "optimization_cycle_completed",
                customer_id=customer_id,
                execution_time_seconds=results.get('execution_time_seconds'),
                total_decisions=results.get('optimization_summary', {}).get('total_decisions', 0),
                high_confidence_decisions=results.get('optimization_summary', {}).get('high_confidence_decisions', 0),
                decision_types=results.get('optimization_summary', {}).get('decision_types', {}),
                data_collection_success=results.get('data_collection_summary', {}),
                event_id=self.event_counters['optimization_completions'],
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging optimization completion: {str(e)}")
    
    def log_optimization_error(
        self, 
        customer_id: str, 
        error_message: str,
        error_type: str = "unknown"
    ):
        """Log optimization error"""
        try:
            if not self.enabled:
                return
            
            self.event_counters['optimization_errors'] += 1
            
            self.struct_logger.error(
                "optimization_cycle_error",
                customer_id=customer_id,
                error_message=error_message,
                error_type=error_type,
                event_id=self.event_counters['optimization_errors'],
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging optimization error: {str(e)}")
    
    def log_decision_execution(
        self,
        customer_id: str,
        decision_id: str,
        entity_type: str,
        entity_id: str,
        action: str,
        status: str,
        details: Optional[Dict[str, Any]] = None
    ):
        """Log decision execution"""
        try:
            if not self.enabled:
                return
            
            if status == "completed":
                self.event_counters['decisions_executed'] += 1
            
            self.struct_logger.info(
                "decision_executed",
                customer_id=customer_id,
                decision_id=decision_id,
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                status=status,
                details=details or {},
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging decision execution: {str(e)}")
    
    def log_api_call(
        self,
        customer_id: str,
        api_method: str,
        duration_seconds: float,
        success: bool,
        error_message: Optional[str] = None
    ):
        """Log API call"""
        try:
            if not self.enabled:
                return
            
            self.event_counters['api_calls'] += 1
            if not success:
                self.event_counters['api_errors'] += 1
            
            log_data = {
                "api_call": True,
                "customer_id": customer_id,
                "api_method": api_method,
                "duration_seconds": duration_seconds,
                "success": success,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            if error_message:
                log_data["error_message"] = error_message
            
            if success:
                self.struct_logger.info("api_call_success", **log_data)
            else:
                self.struct_logger.error("api_call_error", **log_data)
                
        except Exception as e:
            logger.error(f"Error logging API call: {str(e)}")
    
    def log_performance_metric(
        self,
        customer_id: str,
        metric_name: str,
        metric_value: float,
        entity_type: str = "account",
        entity_id: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ):
        """Log performance metric"""
        try:
            if not self.enabled:
                return
            
            self.struct_logger.info(
                "performance_metric",
                customer_id=customer_id,
                metric_name=metric_name,
                metric_value=metric_value,
                entity_type=entity_type,
                entity_id=entity_id,
                tags=tags or {},
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging performance metric: {str(e)}")
    
    def log_data_collection_stats(
        self,
        customer_id: str,
        collection_type: str,
        records_collected: int,
        duration_seconds: float,
        success: bool
    ):
        """Log data collection statistics"""
        try:
            if not self.enabled:
                return
            
            self.struct_logger.info(
                "data_collection_stats",
                customer_id=customer_id,
                collection_type=collection_type,
                records_collected=records_collected,
                duration_seconds=duration_seconds,
                success=success,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging data collection stats: {str(e)}")
    
    def log_rule_triggered(
        self,
        customer_id: str,
        rule_name: str,
        entity_type: str,
        entity_id: str,
        rule_conditions: List[Dict[str, Any]],
        triggered_actions: List[str]
    ):
        """Log rule engine trigger"""
        try:
            if not self.enabled:
                return
            
            self.struct_logger.info(
                "rule_triggered",
                customer_id=customer_id,
                rule_name=rule_name,
                entity_type=entity_type,
                entity_id=entity_id,
                rule_conditions=rule_conditions,
                triggered_actions=triggered_actions,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging rule trigger: {str(e)}")
    
    def log_ml_prediction(
        self,
        customer_id: str,
        entity_type: str,
        entity_id: str,
        model_version: str,
        predictions: Dict[str, float],
        confidence: float,
        feature_importance: Dict[str, float]
    ):
        """Log ML prediction"""
        try:
            if not self.enabled:
                return
            
            self.struct_logger.info(
                "ml_prediction",
                customer_id=customer_id,
                entity_type=entity_type,
                entity_id=entity_id,
                model_version=model_version,
                predictions=predictions,
                confidence=confidence,
                feature_importance=feature_importance,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging ML prediction: {str(e)}")
    
    def log_alert(
        self,
        alert_type: str,
        severity: str,
        message: str,
        customer_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """Log alert"""
        try:
            if not self.enabled:
                return
            
            log_method = {
                'critical': self.struct_logger.critical,
                'error': self.struct_logger.error,
                'warning': self.struct_logger.warning,
                'info': self.struct_logger.info
            }.get(severity.lower(), self.struct_logger.info)
            
            log_method(
                "alert",
                alert_type=alert_type,
                severity=severity,
                message=message,
                customer_id=customer_id,
                details=details or {},
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Error logging alert: {str(e)}")
    
    def get_event_stats(self) -> Dict[str, Any]:
        """Get event statistics"""
        return {
            'event_counters': self.event_counters.copy(),
            'success_rates': {
                'optimization_success_rate': (
                    self.event_counters['optimization_completions'] / 
                    max(1, self.event_counters['optimization_starts'])
                ),
                'api_success_rate': (
                    (self.event_counters['api_calls'] - self.event_counters['api_errors']) /
                    max(1, self.event_counters['api_calls'])
                )
            },
            'enabled': self.enabled,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def export_logs(
        self, 
        start_date: datetime, 
        end_date: datetime,
        output_file: str,
        event_types: Optional[List[str]] = None
    ) -> bool:
        """
        Export logs for a date range
        
        Args:
            start_date: Start date for export
            end_date: End date for export  
            output_file: Output file path
            event_types: Optional filter by event types
            
        Returns:
            True if exported successfully
        """
        try:
            # This is a placeholder implementation
            # In a real system, this would query the log storage
            # (file system, database, or log aggregation service)
            
            logger.info(f"Log export requested from {start_date} to {end_date}")
            logger.info(f"Output file: {output_file}")
            
            # Create sample export
            export_data = {
                'export_metadata': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'event_types': event_types,
                    'export_timestamp': datetime.utcnow().isoformat()
                },
                'event_summary': self.get_event_stats(),
                'note': 'This is a placeholder export. Implement log storage integration for full functionality.'
            }
            
            # Write to file
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            with open(output_file, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            logger.info(f"Log export completed: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting logs: {str(e)}")
            return False
    
    def reset_counters(self):
        """Reset event counters"""
        for key in self.event_counters:
            self.event_counters[key] = 0
        
        logger.info("Event counters reset")