"""
Main Decision Engine Module

Orchestrates optimization decisions using rules, ML predictions, and decision matrix.
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from .rules import RuleEngine
from .ml_predictor import MLPerformancePredictor
from .decision_matrix import DecisionMatrix
from ..data.metrics import PerformanceMetrics

logger = logging.getLogger(__name__)


class OptimizationAction(Enum):
    """Types of optimization actions"""
    INCREASE_BID = "increase_bid"
    DECREASE_BID = "decrease_bid"
    PAUSE_KEYWORD = "pause_keyword"
    ENABLE_KEYWORD = "enable_keyword"
    INCREASE_BUDGET = "increase_budget"
    DECREASE_BUDGET = "decrease_budget"
    PAUSE_AD_GROUP = "pause_ad_group"
    ENABLE_AD_GROUP = "enable_ad_group"
    PAUSE_CAMPAIGN = "pause_campaign"
    ENABLE_CAMPAIGN = "enable_campaign"
    ADD_NEGATIVE_KEYWORD = "add_negative_keyword"
    ADJUST_TARGETING = "adjust_targeting"
    NO_ACTION = "no_action"


@dataclass
class OptimizationDecision:
    """Represents an optimization decision"""
    entity_type: str  # campaign, ad_group, keyword
    entity_id: str
    action: OptimizationAction
    current_value: Optional[float] = None
    recommended_value: Optional[float] = None
    confidence: float = 0.0
    reasoning: str = ""
    expected_impact: Optional[Dict[str, float]] = None
    priority: int = 1  # 1=highest, 5=lowest
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class DecisionEngine:
    """
    Main decision engine for Google Ads optimization
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize decision engine
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.rule_engine = RuleEngine(config.get('rules', {}))
        self.ml_predictor = MLPerformancePredictor(config.get('ml', {}))
        self.decision_matrix = DecisionMatrix(config.get('decision_matrix', {}))
        
        # Decision history for learning
        self.decision_history: List[OptimizationDecision] = []
        
        logger.info("Decision engine initialized")
    
    def optimize_campaigns(
        self, 
        campaign_metrics: Dict[str, Dict[str, Any]]
    ) -> List[OptimizationDecision]:
        """
        Generate optimization decisions for campaigns
        
        Args:
            campaign_metrics: Campaign performance data
            
        Returns:
            List of optimization decisions
        """
        try:
            decisions = []
            
            for campaign_id, data in campaign_metrics.items():
                metrics = data['metrics']
                campaign_info = {
                    'id': campaign_id,
                    'name': data.get('name', ''),
                    'status': data.get('status', ''),
                    'type': data.get('type', ''),
                    'metrics': metrics
                }
                
                # Apply rule-based decisions
                rule_decisions = self.rule_engine.evaluate_campaign_rules(campaign_info)
                
                # Get ML predictions
                ml_prediction = self.ml_predictor.predict_campaign_performance(campaign_info)
                
                # Generate final decisions using decision matrix
                campaign_decisions = self.decision_matrix.generate_campaign_decisions(
                    campaign_info, rule_decisions, ml_prediction
                )
                
                decisions.extend(campaign_decisions)
            
            # Sort by priority and confidence
            decisions.sort(key=lambda d: (d.priority, -d.confidence))
            
            logger.info(f"Generated {len(decisions)} campaign optimization decisions")
            return decisions
            
        except Exception as e:
            logger.error(f"Error optimizing campaigns: {str(e)}")
            return []
    
    def optimize_ad_groups(
        self,
        ad_group_metrics: Dict[str, Dict[str, Any]]
    ) -> List[OptimizationDecision]:
        """
        Generate optimization decisions for ad groups
        
        Args:
            ad_group_metrics: Ad group performance data
            
        Returns:
            List of optimization decisions
        """
        try:
            decisions = []
            
            for ad_group_id, data in ad_group_metrics.items():
                metrics = data['metrics']
                ad_group_info = {
                    'id': ad_group_id,
                    'name': data.get('name', ''),
                    'status': data.get('status', ''),
                    'campaign_id': data.get('campaign_id', ''),
                    'cpc_bid_micros': data.get('cpc_bid_micros', 0),
                    'metrics': metrics
                }
                
                # Apply rule-based decisions
                rule_decisions = self.rule_engine.evaluate_ad_group_rules(ad_group_info)
                
                # Get ML predictions
                ml_prediction = self.ml_predictor.predict_ad_group_performance(ad_group_info)
                
                # Generate final decisions
                ad_group_decisions = self.decision_matrix.generate_ad_group_decisions(
                    ad_group_info, rule_decisions, ml_prediction
                )
                
                decisions.extend(ad_group_decisions)
            
            decisions.sort(key=lambda d: (d.priority, -d.confidence))
            
            logger.info(f"Generated {len(decisions)} ad group optimization decisions")
            return decisions
            
        except Exception as e:
            logger.error(f"Error optimizing ad groups: {str(e)}")
            return []
    
    def optimize_keywords(
        self,
        keyword_metrics: Dict[str, Dict[str, Any]]
    ) -> List[OptimizationDecision]:
        """
        Generate optimization decisions for keywords
        
        Args:
            keyword_metrics: Keyword performance data
            
        Returns:
            List of optimization decisions
        """
        try:
            decisions = []
            
            for keyword_id, data in keyword_metrics.items():
                metrics = data['metrics']
                keyword_info = {
                    'id': keyword_id,
                    'text': data.get('text', ''),
                    'match_type': data.get('match_type', ''),
                    'status': data.get('status', ''),
                    'ad_group_id': data.get('ad_group_id', ''),
                    'campaign_id': data.get('campaign_id', ''),
                    'cpc_bid_micros': data.get('cpc_bid_micros', 0),
                    'quality_score': data.get('quality_score'),
                    'search_impression_share': data.get('search_impression_share'),
                    'metrics': metrics
                }
                
                # Apply rule-based decisions
                rule_decisions = self.rule_engine.evaluate_keyword_rules(keyword_info)
                
                # Get ML predictions
                ml_prediction = self.ml_predictor.predict_keyword_performance(keyword_info)
                
                # Generate final decisions
                keyword_decisions = self.decision_matrix.generate_keyword_decisions(
                    keyword_info, rule_decisions, ml_prediction
                )
                
                decisions.extend(keyword_decisions)
            
            decisions.sort(key=lambda d: (d.priority, -d.confidence))
            
            logger.info(f"Generated {len(decisions)} keyword optimization decisions")
            return decisions
            
        except Exception as e:
            logger.error(f"Error optimizing keywords: {str(e)}")
            return []
    
    def optimize_budgets(
        self,
        campaign_metrics: Dict[str, Dict[str, Any]],
        total_budget_limit: Optional[float] = None
    ) -> List[OptimizationDecision]:
        """
        Generate budget allocation decisions
        
        Args:
            campaign_metrics: Campaign performance data
            total_budget_limit: Optional total budget constraint
            
        Returns:
            List of budget optimization decisions
        """
        try:
            decisions = []
            
            # Calculate current performance metrics
            campaign_performance = []
            total_current_budget = 0
            
            for campaign_id, data in campaign_metrics.items():
                metrics = data['metrics']
                current_budget = data.get('budget_amount', 0)
                
                performance_score = self._calculate_performance_score(metrics)
                
                campaign_performance.append({
                    'id': campaign_id,
                    'current_budget': current_budget,
                    'performance_score': performance_score,
                    'roas': metrics.roas,
                    'cost': metrics.cost,
                    'conversions': metrics.conversions,
                    'data': data
                })
                
                total_current_budget += current_budget
            
            # Sort by performance score
            campaign_performance.sort(key=lambda x: x['performance_score'], reverse=True)
            
            # Determine budget reallocation
            if total_budget_limit:
                budget_decisions = self._reallocate_budgets_constrained(
                    campaign_performance, total_budget_limit
                )
            else:
                budget_decisions = self._reallocate_budgets_unconstrained(
                    campaign_performance
                )
            
            decisions.extend(budget_decisions)
            
            logger.info(f"Generated {len(decisions)} budget optimization decisions")
            return decisions
            
        except Exception as e:
            logger.error(f"Error optimizing budgets: {str(e)}")
            return []
    
    def _calculate_performance_score(self, metrics: PerformanceMetrics) -> float:
        """
        Calculate overall performance score for an entity
        
        Args:
            metrics: Performance metrics
            
        Returns:
            Performance score (0-100)
        """
        try:
            # Weighted score based on multiple factors
            weights = {
                'roas': 0.4,
                'conversion_rate': 0.3,
                'ctr': 0.2,
                'cost_efficiency': 0.1
            }
            
            # Normalize metrics (example thresholds)
            roas_score = min(metrics.roas * 20, 100)  # ROAS of 5 = 100 points
            conv_rate_score = min(metrics.conversion_rate * 1000, 100)  # 10% conv rate = 100 points
            ctr_score = min(metrics.ctr * 1000, 100)  # 10% CTR = 100 points
            
            # Cost efficiency (lower cost per conversion is better)
            if metrics.cost_per_conversion > 0:
                cost_eff_score = max(0, 100 - metrics.cost_per_conversion * 5)
            else:
                cost_eff_score = 50  # Neutral if no conversions
            
            score = (
                roas_score * weights['roas'] +
                conv_rate_score * weights['conversion_rate'] +
                ctr_score * weights['ctr'] +
                cost_eff_score * weights['cost_efficiency']
            )
            
            return max(0, min(100, score))
            
        except Exception as e:
            logger.error(f"Error calculating performance score: {str(e)}")
            return 0
    
    def _reallocate_budgets_constrained(
        self,
        campaign_performance: List[Dict[str, Any]],
        total_budget: float
    ) -> List[OptimizationDecision]:
        """
        Reallocate budgets with total budget constraint
        
        Args:
            campaign_performance: Campaign performance data
            total_budget: Total budget limit
            
        Returns:
            List of budget decisions
        """
        decisions = []
        
        try:
            # Allocate budget based on performance scores
            total_performance_score = sum(cp['performance_score'] for cp in campaign_performance)
            
            if total_performance_score <= 0:
                return decisions
            
            for campaign in campaign_performance:
                # Calculate new budget allocation
                budget_share = campaign['performance_score'] / total_performance_score
                new_budget = total_budget * budget_share
                
                # Don't make drastic changes
                current_budget = campaign['current_budget']
                max_change = 0.5  # Maximum 50% change
                
                if current_budget > 0:
                    change_ratio = new_budget / current_budget
                    if change_ratio > (1 + max_change):
                        new_budget = current_budget * (1 + max_change)
                    elif change_ratio < (1 - max_change):
                        new_budget = current_budget * (1 - max_change)
                
                # Create decision if significant change
                if abs(new_budget - current_budget) / max(current_budget, 1) > 0.1:  # 10% threshold
                    
                    action = OptimizationAction.INCREASE_BUDGET if new_budget > current_budget else OptimizationAction.DECREASE_BUDGET
                    
                    decision = OptimizationDecision(
                        entity_type="campaign",
                        entity_id=campaign['id'],
                        action=action,
                        current_value=current_budget,
                        recommended_value=new_budget,
                        confidence=0.8,
                        reasoning=f"Performance score: {campaign['performance_score']:.1f}, budget reallocation",
                        priority=2
                    )
                    decisions.append(decision)
            
        except Exception as e:
            logger.error(f"Error in constrained budget reallocation: {str(e)}")
        
        return decisions
    
    def _reallocate_budgets_unconstrained(
        self,
        campaign_performance: List[Dict[str, Any]]
    ) -> List[OptimizationDecision]:
        """
        Reallocate budgets without total constraint
        
        Args:
            campaign_performance: Campaign performance data
            
        Returns:
            List of budget decisions
        """
        decisions = []
        
        try:
            for campaign in campaign_performance:
                current_budget = campaign['current_budget']
                roas = campaign['roas']
                
                # Simple rule-based budget adjustment
                if roas > 3.0 and campaign['performance_score'] > 70:
                    # High performing - increase budget
                    new_budget = current_budget * 1.2
                    action = OptimizationAction.INCREASE_BUDGET
                    reasoning = f"High ROAS ({roas:.2f}) and performance score ({campaign['performance_score']:.1f})"
                    confidence = 0.9
                    
                elif roas < 1.0 and campaign['performance_score'] < 30:
                    # Poor performing - decrease budget
                    new_budget = current_budget * 0.8
                    action = OptimizationAction.DECREASE_BUDGET
                    reasoning = f"Low ROAS ({roas:.2f}) and performance score ({campaign['performance_score']:.1f})"
                    confidence = 0.8
                    
                else:
                    # No change needed
                    continue
                
                decision = OptimizationDecision(
                    entity_type="campaign",
                    entity_id=campaign['id'],
                    action=action,
                    current_value=current_budget,
                    recommended_value=new_budget,
                    confidence=confidence,
                    reasoning=reasoning,
                    priority=3
                )
                decisions.append(decision)
            
        except Exception as e:
            logger.error(f"Error in unconstrained budget reallocation: {str(e)}")
        
        return decisions
    
    def record_decision_outcome(
        self,
        decision: OptimizationDecision,
        actual_impact: Dict[str, float],
        success: bool
    ):
        """
        Record the outcome of an optimization decision for learning
        
        Args:
            decision: Original decision
            actual_impact: Actual performance impact
            success: Whether the decision was successful
        """
        try:
            # Store decision with outcome
            decision_record = {
                'decision': decision,
                'actual_impact': actual_impact,
                'success': success,
                'recorded_at': datetime.utcnow()
            }
            
            self.decision_history.append(decision_record)
            
            # Update ML model with new data
            self.ml_predictor.update_with_outcome(decision_record)
            
            # Update rules based on outcomes
            self.rule_engine.update_with_outcome(decision_record)
            
            logger.info(f"Recorded outcome for decision {decision.entity_id}: success={success}")
            
        except Exception as e:
            logger.error(f"Error recording decision outcome: {str(e)}")
    
    def get_optimization_summary(self) -> Dict[str, Any]:
        """
        Get summary of optimization engine performance
        
        Returns:
            Summary dictionary
        """
        try:
            recent_decisions = [d for d in self.decision_history 
                              if (datetime.utcnow() - d['recorded_at']).days <= 30]
            
            if not recent_decisions:
                return {'message': 'No recent decisions recorded'}
            
            successful_decisions = [d for d in recent_decisions if d['success']]
            success_rate = len(successful_decisions) / len(recent_decisions)
            
            # Analyze by action type
            action_stats = {}
            for decision_record in recent_decisions:
                action = decision_record['decision'].action.value
                if action not in action_stats:
                    action_stats[action] = {'total': 0, 'successful': 0}
                
                action_stats[action]['total'] += 1
                if decision_record['success']:
                    action_stats[action]['successful'] += 1
            
            # Calculate success rates by action
            for action, stats in action_stats.items():
                stats['success_rate'] = stats['successful'] / stats['total'] if stats['total'] > 0 else 0
            
            return {
                'total_decisions': len(recent_decisions),
                'successful_decisions': len(successful_decisions),
                'overall_success_rate': success_rate,
                'action_statistics': action_stats,
                'engine_status': {
                    'rules_active': len(self.rule_engine.active_rules),
                    'ml_model_trained': self.ml_predictor.is_trained(),
                    'decision_matrix_configured': self.decision_matrix.is_configured()
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating optimization summary: {str(e)}")
            return {'error': str(e)}