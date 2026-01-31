"""
Main Google Ads Automation Agent

Orchestrates all components to provide intelligent Google Ads campaign management.
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass

from .auth.authenticator import GoogleAdsAuthenticator
from .data.collector import DataCollector
from .data.api_client import GoogleAdsAPIClient
from .engine.optimizer import DecisionEngine
from .workflow.state_machine import WorkflowStateMachine, WorkflowContext
from .config.manager import ConfigManager
from .monitoring.logger import StructuredLogger

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    """Configuration for the Google Ads Agent"""
    customer_id: str
    config_path: str
    monitoring_interval: int = 3600  # 1 hour
    auto_execute: bool = False
    max_concurrent_optimizations: int = 3
    
    
class GoogleAdsAgent:
    """
    Main Google Ads Automation Agent
    
    Orchestrates authentication, data collection, optimization decisions,
    and automated execution for Google Ads campaigns.
    """
    
    def __init__(self, config_path: str):
        """
        Initialize Google Ads Agent
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        
        # Load configuration
        self.config_manager = ConfigManager(config_path)
        self.config = self.config_manager.load_config()
        
        # Initialize components
        self.authenticator = None
        self.api_client = None
        self.data_collector = None
        self.decision_engine = None
        self.workflow_machine = None
        self.structured_logger = None
        
        # Agent state
        self.is_running = False
        self.active_workflows: Dict[str, WorkflowStateMachine] = {}
        
        # Initialize structured logging
        self._setup_logging()
        
        # Initialize components
        self._initialize_components()
        
        logger.info("Google Ads Agent initialized")
    
    def _setup_logging(self):
        """Setup structured logging"""
        try:
            self.structured_logger = StructuredLogger(
                self.config.get('logging', {})
            )
            logger.info("Structured logging initialized")
        except Exception as e:
            logger.error(f"Failed to setup structured logging: {str(e)}")
    
    def _initialize_components(self):
        """Initialize all agent components"""
        try:
            # Initialize authenticator
            self.authenticator = GoogleAdsAuthenticator()
            
            # Initialize decision engine
            self.decision_engine = DecisionEngine(
                self.config.get('optimization', {})
            )
            
            logger.info("Agent components initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {str(e)}")
            raise
    
    async def authenticate(self, client_secrets_path: str, customer_id: str) -> bool:
        """
        Authenticate with Google Ads API
        
        Args:
            client_secrets_path: Path to OAuth client secrets
            customer_id: Google Ads customer ID
            
        Returns:
            True if authentication successful
        """
        try:
            client = self.authenticator.authenticate(client_secrets_path, customer_id)
            
            # Initialize API client and data collector
            self.api_client = GoogleAdsAPIClient(client)
            self.data_collector = DataCollector(self.api_client)
            
            logger.info(f"Successfully authenticated for customer: {customer_id}")
            return True
            
        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            return False
    
    async def run_optimization_cycle(
        self, 
        customer_id: str, 
        campaign_ids: Optional[List[str]] = None,
        optimization_type: str = "full"
    ) -> Dict[str, Any]:
        """
        Run a complete optimization cycle
        
        Args:
            customer_id: Google Ads customer ID
            campaign_ids: Optional list of campaign IDs to optimize
            optimization_type: Type of optimization (full, budget_only, bid_only)
            
        Returns:
            Optimization results summary
        """
        try:
            if not self.api_client:
                raise ValueError("Not authenticated. Call authenticate() first.")
            
            start_time = datetime.utcnow()
            
            # Log optimization start
            if self.structured_logger:
                self.structured_logger.log_optimization_start(
                    customer_id, campaign_ids, optimization_type
                )
            
            # Collect performance data
            logger.info("Starting data collection...")
            data_results = await self.data_collector.collect_all_performance_data(
                customer_id, campaign_ids
            )
            
            if not any(result.success for result in data_results.values()):
                raise ValueError("Failed to collect any performance data")
            
            # Generate optimization decisions
            logger.info("Generating optimization decisions...")
            all_decisions = []
            
            if optimization_type in ["full", "campaign"]:
                if data_results.get('campaigns') and data_results['campaigns'].success:
                    campaign_metrics = self.data_collector.metrics_collector.process_campaign_data(
                        data_results['campaigns'].data
                    )
                    campaign_decisions = self.decision_engine.optimize_campaigns(campaign_metrics)
                    all_decisions.extend(campaign_decisions)
            
            if optimization_type in ["full", "ad_group"]:
                if data_results.get('ad_groups') and data_results['ad_groups'].success:
                    ad_group_metrics = self.data_collector.metrics_collector.process_ad_group_data(
                        data_results['ad_groups'].data
                    )
                    ad_group_decisions = self.decision_engine.optimize_ad_groups(ad_group_metrics)
                    all_decisions.extend(ad_group_decisions)
            
            if optimization_type in ["full", "keyword"]:
                if data_results.get('keywords') and data_results['keywords'].success:
                    keyword_metrics = self.data_collector.metrics_collector.process_keyword_data(
                        data_results['keywords'].data
                    )
                    keyword_decisions = self.decision_engine.optimize_keywords(keyword_metrics)
                    all_decisions.extend(keyword_decisions)
            
            if optimization_type in ["full", "budget"]:
                if data_results.get('campaigns') and data_results['campaigns'].success:
                    campaign_metrics = self.data_collector.metrics_collector.process_campaign_data(
                        data_results['campaigns'].data
                    )
                    budget_decisions = self.decision_engine.optimize_budgets(campaign_metrics)
                    all_decisions.extend(budget_decisions)
            
            # Filter decisions by confidence and priority
            high_confidence_decisions = [
                d for d in all_decisions 
                if d.confidence >= self.config.get('optimization', {}).get('min_confidence', 0.6)
            ]
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Create results summary
            results = {
                'success': True,
                'execution_time_seconds': execution_time,
                'data_collection_summary': {
                    name: {'success': result.success, 'record_count': len(result.data) if result.success else 0}
                    for name, result in data_results.items()
                },
                'optimization_summary': {
                    'total_decisions': len(all_decisions),
                    'high_confidence_decisions': len(high_confidence_decisions),
                    'decision_types': self._summarize_decision_types(all_decisions),
                },
                'decisions': [self._decision_to_dict(d) for d in high_confidence_decisions],
                'timestamp': datetime.utcnow()
            }
            
            # Log optimization completion
            if self.structured_logger:
                self.structured_logger.log_optimization_complete(
                    customer_id, results
                )
            
            logger.info(f"Optimization cycle completed: {len(high_confidence_decisions)} high-confidence decisions")
            return results
            
        except Exception as e:
            error_msg = f"Optimization cycle failed: {str(e)}"
            logger.error(error_msg)
            
            if self.structured_logger:
                self.structured_logger.log_optimization_error(customer_id, error_msg)
            
            return {
                'success': False,
                'error': error_msg,
                'timestamp': datetime.utcnow()
            }
    
    async def start_automated_optimization(
        self,
        customer_id: str,
        interval_hours: int = 6,
        campaign_ids: Optional[List[str]] = None
    ) -> bool:
        """
        Start automated optimization with regular intervals
        
        Args:
            customer_id: Google Ads customer ID
            interval_hours: Hours between optimization cycles
            campaign_ids: Optional campaign filter
            
        Returns:
            True if started successfully
        """
        try:
            if customer_id in self.active_workflows:
                logger.warning(f"Automated optimization already running for customer: {customer_id}")
                return False
            
            # Create workflow state machine
            workflow_config = {
                'monitoring_duration_seconds': 30,
                'auto_reset_on_error': True
            }
            workflow = WorkflowStateMachine(workflow_config)
            
            # Create workflow context
            context = WorkflowContext(
                customer_id=customer_id,
                campaign_ids=campaign_ids,
                optimization_type="full"
            )
            
            # Start workflow
            success = await workflow.start_optimization(context)
            
            if success:
                self.active_workflows[customer_id] = workflow
                
                # Schedule recurring optimization
                asyncio.create_task(
                    self._run_scheduled_optimization(customer_id, interval_hours)
                )
                
                logger.info(f"Automated optimization started for customer: {customer_id}")
                return True
            else:
                logger.error(f"Failed to start workflow for customer: {customer_id}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to start automated optimization: {str(e)}")
            return False
    
    async def stop_automated_optimization(self, customer_id: str) -> bool:
        """
        Stop automated optimization for a customer
        
        Args:
            customer_id: Google Ads customer ID
            
        Returns:
            True if stopped successfully
        """
        try:
            if customer_id not in self.active_workflows:
                logger.warning(f"No active optimization found for customer: {customer_id}")
                return False
            
            workflow = self.active_workflows[customer_id]
            workflow.stop()
            
            del self.active_workflows[customer_id]
            
            logger.info(f"Automated optimization stopped for customer: {customer_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop automated optimization: {str(e)}")
            return False
    
    async def _run_scheduled_optimization(self, customer_id: str, interval_hours: int):
        """
        Run optimization on schedule
        
        Args:
            customer_id: Google Ads customer ID
            interval_hours: Hours between cycles
        """
        try:
            while customer_id in self.active_workflows:
                # Wait for next cycle
                await asyncio.sleep(interval_hours * 3600)
                
                if customer_id not in self.active_workflows:
                    break
                
                # Run optimization cycle
                logger.info(f"Running scheduled optimization for customer: {customer_id}")
                
                try:
                    results = await self.run_optimization_cycle(customer_id)
                    
                    if results['success']:
                        logger.info(f"Scheduled optimization completed successfully for {customer_id}")
                    else:
                        logger.error(f"Scheduled optimization failed for {customer_id}: {results.get('error')}")
                        
                except Exception as e:
                    logger.error(f"Error in scheduled optimization for {customer_id}: {str(e)}")
                    
        except Exception as e:
            logger.error(f"Error in scheduled optimization loop: {str(e)}")
            
        finally:
            # Cleanup
            if customer_id in self.active_workflows:
                del self.active_workflows[customer_id]
    
    async def get_performance_report(
        self, 
        customer_id: str,
        date_range: Optional[tuple] = None,
        include_forecasts: bool = False
    ) -> Dict[str, Any]:
        """
        Generate comprehensive performance report
        
        Args:
            customer_id: Google Ads customer ID
            date_range: Optional (start_date, end_date) tuple
            include_forecasts: Whether to include ML forecasts
            
        Returns:
            Performance report
        """
        try:
            if not self.api_client:
                raise ValueError("Not authenticated. Call authenticate() first.")
            
            # Collect current data
            data_results = await self.data_collector.collect_all_performance_data(
                customer_id, date_range=date_range
            )
            
            # Generate performance summary
            campaign_metrics = {}
            ad_group_metrics = {}
            keyword_metrics = {}
            
            if data_results.get('campaigns') and data_results['campaigns'].success:
                campaign_metrics = self.data_collector.metrics_collector.process_campaign_data(
                    data_results['campaigns'].data
                )
            
            if data_results.get('ad_groups') and data_results['ad_groups'].success:
                ad_group_metrics = self.data_collector.metrics_collector.process_ad_group_data(
                    data_results['ad_groups'].data
                )
            
            if data_results.get('keywords') and data_results['keywords'].success:
                keyword_metrics = self.data_collector.metrics_collector.process_keyword_data(
                    data_results['keywords'].data
                )
            
            # Generate comprehensive summary
            performance_summary = self.data_collector.metrics_collector.generate_performance_summary(
                campaign_metrics, ad_group_metrics, keyword_metrics
            )
            
            # Add forecasts if requested
            forecasts = {}
            if include_forecasts and self.decision_engine.ml_predictor.is_trained():
                # Generate ML predictions for campaigns
                for campaign_id, campaign_data in campaign_metrics.items():
                    prediction = self.decision_engine.ml_predictor.predict_campaign_performance(campaign_data)
                    if prediction.confidence > 0.5:
                        forecasts[campaign_id] = {
                            'predicted_performance': prediction.predicted_performance,
                            'confidence': prediction.confidence
                        }
            
            report = {
                'customer_id': customer_id,
                'report_date': datetime.utcnow(),
                'date_range': date_range,
                'performance_summary': performance_summary,
                'data_freshness': {
                    name: result.timestamp if result.success else None
                    for name, result in data_results.items()
                },
                'optimization_engine_status': self.decision_engine.get_optimization_summary(),
                'forecasts': forecasts if include_forecasts else None
            }
            
            logger.info(f"Performance report generated for customer: {customer_id}")
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate performance report: {str(e)}")
            return {
                'customer_id': customer_id,
                'error': str(e),
                'timestamp': datetime.utcnow()
            }
    
    def get_agent_status(self) -> Dict[str, Any]:
        """
        Get comprehensive agent status
        
        Returns:
            Agent status dictionary
        """
        try:
            status = {
                'agent_initialized': True,
                'authenticated': self.api_client is not None,
                'active_workflows': len(self.active_workflows),
                'workflow_customers': list(self.active_workflows.keys()),
                'components': {
                    'authenticator': self.authenticator is not None,
                    'api_client': self.api_client is not None,
                    'data_collector': self.data_collector is not None,
                    'decision_engine': self.decision_engine is not None,
                    'structured_logger': self.structured_logger is not None,
                }
            }
            
            # Add component-specific status
            if self.decision_engine:
                status['optimization_engine'] = self.decision_engine.get_optimization_summary()
            
            if self.data_collector:
                status['rate_limiter'] = self.data_collector.rate_limiter.get_stats()
            
            # Add workflow statuses
            workflow_statuses = {}
            for customer_id, workflow in self.active_workflows.items():
                workflow_statuses[customer_id] = workflow.get_stats()
            status['workflow_statuses'] = workflow_statuses
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting agent status: {str(e)}")
            return {
                'error': str(e),
                'timestamp': datetime.utcnow()
            }
    
    def _summarize_decision_types(self, decisions: List) -> Dict[str, int]:
        """Summarize decision types"""
        summary = {}
        for decision in decisions:
            action = decision.action.value
            summary[action] = summary.get(action, 0) + 1
        return summary
    
    def _decision_to_dict(self, decision) -> Dict[str, Any]:
        """Convert decision object to dictionary"""
        return {
            'entity_type': decision.entity_type,
            'entity_id': decision.entity_id,
            'action': decision.action.value,
            'current_value': decision.current_value,
            'recommended_value': decision.recommended_value,
            'confidence': decision.confidence,
            'reasoning': decision.reasoning,
            'priority': decision.priority,
            'expected_impact': decision.expected_impact,
            'timestamp': decision.timestamp
        }
    
    async def shutdown(self):
        """Shutdown the agent and cleanup resources"""
        try:
            # Stop all active workflows
            for customer_id in list(self.active_workflows.keys()):
                await self.stop_automated_optimization(customer_id)
            
            # Cleanup data collector
            if self.data_collector:
                self.data_collector.close()
            
            logger.info("Google Ads Agent shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during agent shutdown: {str(e)}")