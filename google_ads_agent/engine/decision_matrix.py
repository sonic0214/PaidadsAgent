"""
Decision Matrix Module

Combines rule-based decisions and ML predictions to generate final optimization decisions.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import numpy as np

from .optimizer import OptimizationDecision, OptimizationAction
from .ml_predictor import MLPrediction

logger = logging.getLogger(__name__)


@dataclass
class DecisionWeight:
    """Weights for different decision factors"""
    rule_based: float = 0.6
    ml_prediction: float = 0.3
    historical_performance: float = 0.1


class DecisionMatrix:
    """
    Decision matrix that combines multiple inputs to generate final optimization decisions
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize decision matrix
        
        Args:
            config: Decision matrix configuration
        """
        self.config = config
        
        # Decision weights
        weights_config = config.get('weights', {})
        self.weights = DecisionWeight(
            rule_based=weights_config.get('rule_based', 0.6),
            ml_prediction=weights_config.get('ml_prediction', 0.3),
            historical_performance=weights_config.get('historical_performance', 0.1)
        )
        
        # Confidence thresholds
        self.confidence_thresholds = config.get('confidence_thresholds', {
            'high': 0.8,
            'medium': 0.6,
            'low': 0.4
        })
        
        # Risk tolerance
        self.risk_tolerance = config.get('risk_tolerance', 'medium')  # low, medium, high
        
        logger.info("Decision matrix initialized")
    
    def generate_campaign_decisions(
        self,
        campaign_info: Dict[str, Any],
        rule_decisions: List[Dict[str, Any]],
        ml_prediction: MLPrediction
    ) -> List[OptimizationDecision]:
        """
        Generate final campaign decisions
        
        Args:
            campaign_info: Campaign data
            rule_decisions: Rule-based decision recommendations
            ml_prediction: ML prediction results
            
        Returns:
            List of optimization decisions
        """
        try:
            decisions = []
            
            # Process each rule decision
            for rule_decision in rule_decisions:
                final_decision = self._combine_decision_inputs(
                    campaign_info,
                    rule_decision,
                    ml_prediction,
                    'campaign'
                )
                
                if final_decision:
                    decisions.append(final_decision)
            
            # Generate ML-based decisions if no strong rule triggers
            if not decisions and ml_prediction.confidence > 0.5:
                ml_decisions = self._generate_ml_based_decisions(
                    campaign_info, ml_prediction, 'campaign'
                )
                decisions.extend(ml_decisions)
            
            return decisions
            
        except Exception as e:
            logger.error(f"Error generating campaign decisions: {str(e)}")
            return []
    
    def generate_ad_group_decisions(
        self,
        ad_group_info: Dict[str, Any],
        rule_decisions: List[Dict[str, Any]],
        ml_prediction: MLPrediction
    ) -> List[OptimizationDecision]:
        """
        Generate final ad group decisions
        
        Args:
            ad_group_info: Ad group data
            rule_decisions: Rule-based decision recommendations
            ml_prediction: ML prediction results
            
        Returns:
            List of optimization decisions
        """
        try:
            decisions = []
            
            for rule_decision in rule_decisions:
                final_decision = self._combine_decision_inputs(
                    ad_group_info,
                    rule_decision,
                    ml_prediction,
                    'ad_group'
                )
                
                if final_decision:
                    decisions.append(final_decision)
            
            if not decisions and ml_prediction.confidence > 0.5:
                ml_decisions = self._generate_ml_based_decisions(
                    ad_group_info, ml_prediction, 'ad_group'
                )
                decisions.extend(ml_decisions)
            
            return decisions
            
        except Exception as e:
            logger.error(f"Error generating ad group decisions: {str(e)}")
            return []
    
    def generate_keyword_decisions(
        self,
        keyword_info: Dict[str, Any],
        rule_decisions: List[Dict[str, Any]],
        ml_prediction: MLPrediction
    ) -> List[OptimizationDecision]:
        """
        Generate final keyword decisions
        
        Args:
            keyword_info: Keyword data
            rule_decisions: Rule-based decision recommendations
            ml_prediction: ML prediction results
            
        Returns:
            List of optimization decisions
        """
        try:
            decisions = []
            
            for rule_decision in rule_decisions:
                final_decision = self._combine_decision_inputs(
                    keyword_info,
                    rule_decision,
                    ml_prediction,
                    'keyword'
                )
                
                if final_decision:
                    decisions.append(final_decision)
            
            if not decisions and ml_prediction.confidence > 0.5:
                ml_decisions = self._generate_ml_based_decisions(
                    keyword_info, ml_prediction, 'keyword'
                )
                decisions.extend(ml_decisions)
            
            return decisions
            
        except Exception as e:
            logger.error(f"Error generating keyword decisions: {str(e)}")
            return []
    
    def _combine_decision_inputs(
        self,
        entity_info: Dict[str, Any],
        rule_decision: Dict[str, Any],
        ml_prediction: MLPrediction,
        entity_type: str
    ) -> Optional[OptimizationDecision]:
        """
        Combine rule-based and ML inputs to create final decision
        
        Args:
            entity_info: Entity data
            rule_decision: Rule-based decision
            ml_prediction: ML prediction
            entity_type: Type of entity
            
        Returns:
            Final optimization decision or None
        """
        try:
            action_type = rule_decision['action_type']
            rule_confidence = rule_decision['confidence']
            rule_priority = rule_decision['priority']
            
            # Calculate combined confidence
            combined_confidence = self._calculate_combined_confidence(
                rule_confidence, ml_prediction.confidence, ml_prediction
            )
            
            # Check if confidence meets threshold
            if combined_confidence < self.confidence_thresholds['low']:
                logger.debug(f"Decision confidence too low: {combined_confidence}")
                return None
            
            # Determine action and parameters
            action, current_value, recommended_value = self._determine_action_parameters(
                action_type, entity_info, rule_decision, ml_prediction
            )
            
            if not action:
                return None
            
            # Calculate expected impact
            expected_impact = self._calculate_expected_impact(
                entity_info, action, ml_prediction
            )
            
            # Create decision
            decision = OptimizationDecision(
                entity_type=entity_type,
                entity_id=entity_info['id'],
                action=action,
                current_value=current_value,
                recommended_value=recommended_value,
                confidence=combined_confidence,
                reasoning=self._generate_reasoning(rule_decision, ml_prediction, combined_confidence),
                expected_impact=expected_impact,
                priority=self._adjust_priority_by_confidence(rule_priority, combined_confidence)
            )
            
            return decision
            
        except Exception as e:
            logger.error(f"Error combining decision inputs: {str(e)}")
            return None
    
    def _calculate_combined_confidence(
        self,
        rule_confidence: float,
        ml_confidence: float,
        ml_prediction: MLPrediction
    ) -> float:
        """
        Calculate combined confidence from multiple sources
        
        Args:
            rule_confidence: Confidence from rule engine
            ml_confidence: Confidence from ML model
            ml_prediction: ML prediction object
            
        Returns:
            Combined confidence score
        """
        try:
            # Weight the confidences
            weighted_rule = rule_confidence * self.weights.rule_based
            weighted_ml = ml_confidence * self.weights.ml_prediction
            
            # Add historical performance factor if available
            historical_factor = 0.5  # Default neutral
            if ml_prediction.predicted_performance:
                # Use prediction quality as historical factor proxy
                avg_prediction = np.mean(list(ml_prediction.predicted_performance.values()))
                historical_factor = min(1.0, max(0.1, avg_prediction))
            
            weighted_historical = historical_factor * self.weights.historical_performance
            
            # Combine all factors
            combined = weighted_rule + weighted_ml + weighted_historical
            
            # Apply risk tolerance adjustment
            risk_multiplier = {
                'low': 0.8,     # Conservative
                'medium': 1.0,  # Neutral
                'high': 1.2     # Aggressive
            }.get(self.risk_tolerance, 1.0)
            
            final_confidence = min(0.95, max(0.05, combined * risk_multiplier))
            
            return final_confidence
            
        except Exception as e:
            logger.error(f"Error calculating combined confidence: {str(e)}")
            return 0.5
    
    def _determine_action_parameters(
        self,
        action_type: str,
        entity_info: Dict[str, Any],
        rule_decision: Dict[str, Any],
        ml_prediction: MLPrediction
    ) -> tuple:
        """
        Determine final action and parameters
        
        Args:
            action_type: Type of action from rule
            entity_info: Entity information
            rule_decision: Rule decision
            ml_prediction: ML prediction
            
        Returns:
            Tuple of (action, current_value, recommended_value)
        """
        try:
            current_value = None
            recommended_value = None
            
            # Map action types to OptimizationAction enum
            action_mapping = {
                'increase_bid': OptimizationAction.INCREASE_BID,
                'decrease_bid': OptimizationAction.DECREASE_BID,
                'pause_keyword': OptimizationAction.PAUSE_KEYWORD,
                'enable_keyword': OptimizationAction.ENABLE_KEYWORD,
                'increase_budget': OptimizationAction.INCREASE_BUDGET,
                'decrease_budget': OptimizationAction.DECREASE_BUDGET,
                'pause_ad_group': OptimizationAction.PAUSE_AD_GROUP,
                'enable_ad_group': OptimizationAction.ENABLE_AD_GROUP,
                'pause_campaign': OptimizationAction.PAUSE_CAMPAIGN,
                'enable_campaign': OptimizationAction.ENABLE_CAMPAIGN,
            }
            
            action = action_mapping.get(action_type, OptimizationAction.NO_ACTION)
            
            # Determine current and recommended values based on action type
            if action_type in ['increase_bid', 'decrease_bid']:
                current_value = entity_info.get('cpc_bid_micros', 0) / 1_000_000
                
                # Get multiplier from rule or ML prediction
                multiplier = rule_decision.get('parameters', {}).get('multiplier', 1.1)
                
                # Adjust multiplier based on ML prediction if available
                if ml_prediction.confidence > 0.6:
                    predicted_ctr = ml_prediction.predicted_performance.get('predicted_ctr', 0)
                    if predicted_ctr > 0.02:  # Good predicted CTR
                        multiplier *= 1.05  # Be more aggressive
                    elif predicted_ctr < 0.005:  # Poor predicted CTR
                        multiplier *= 0.95  # Be more conservative
                
                recommended_value = current_value * multiplier
                
            elif action_type in ['increase_budget', 'decrease_budget']:
                current_value = entity_info.get('budget_amount', 0)
                multiplier = rule_decision.get('parameters', {}).get('multiplier', 1.2)
                
                # Adjust based on predicted ROAS
                if ml_prediction.confidence > 0.6:
                    predicted_roas = ml_prediction.predicted_performance.get('predicted_roas', 1.0)
                    if predicted_roas > 3.0:
                        multiplier *= 1.1  # More aggressive for high ROAS
                    elif predicted_roas < 1.0:
                        multiplier *= 0.9  # More conservative for low ROAS
                
                recommended_value = current_value * multiplier
            
            return action, current_value, recommended_value
            
        except Exception as e:
            logger.error(f"Error determining action parameters: {str(e)}")
            return OptimizationAction.NO_ACTION, None, None
    
    def _calculate_expected_impact(
        self,
        entity_info: Dict[str, Any],
        action: OptimizationAction,
        ml_prediction: MLPrediction
    ) -> Dict[str, float]:
        """
        Calculate expected impact of the decision
        
        Args:
            entity_info: Entity information
            action: Optimization action
            ml_prediction: ML prediction
            
        Returns:
            Dictionary of expected impacts
        """
        try:
            current_metrics = entity_info.get('metrics')
            if not current_metrics:
                return {}
            
            expected_impact = {}
            
            # Base impact estimates based on action type
            if action == OptimizationAction.INCREASE_BID:
                expected_impact['clicks_change_pct'] = 10.0
                expected_impact['cost_change_pct'] = 15.0
                expected_impact['conversions_change_pct'] = 8.0
                
            elif action == OptimizationAction.DECREASE_BID:
                expected_impact['clicks_change_pct'] = -10.0
                expected_impact['cost_change_pct'] = -15.0
                expected_impact['conversions_change_pct'] = -8.0
                
            elif action == OptimizationAction.INCREASE_BUDGET:
                expected_impact['impressions_change_pct'] = 20.0
                expected_impact['clicks_change_pct'] = 15.0
                expected_impact['cost_change_pct'] = 20.0
                
            elif action == OptimizationAction.PAUSE_KEYWORD:
                expected_impact['cost_change_pct'] = -100.0
                expected_impact['clicks_change_pct'] = -100.0
                expected_impact['conversions_change_pct'] = -100.0
            
            # Adjust based on ML predictions if available
            if ml_prediction.confidence > 0.5 and ml_prediction.predicted_performance:
                # Use ML predictions to refine impact estimates
                predicted_ctr = ml_prediction.predicted_performance.get('predicted_ctr', 0)
                current_ctr = current_metrics.ctr if hasattr(current_metrics, 'ctr') else 0
                
                if current_ctr > 0 and predicted_ctr > 0:
                    ctr_ratio = predicted_ctr / current_ctr
                    # Adjust click-related impacts based on CTR prediction
                    if 'clicks_change_pct' in expected_impact:
                        expected_impact['clicks_change_pct'] *= ctr_ratio
            
            return expected_impact
            
        except Exception as e:
            logger.error(f"Error calculating expected impact: {str(e)}")
            return {}
    
    def _generate_reasoning(
        self,
        rule_decision: Dict[str, Any],
        ml_prediction: MLPrediction,
        combined_confidence: float
    ) -> str:
        """
        Generate human-readable reasoning for the decision
        
        Args:
            rule_decision: Rule-based decision
            ml_prediction: ML prediction
            combined_confidence: Combined confidence score
            
        Returns:
            Reasoning string
        """
        try:
            reasoning_parts = []
            
            # Add rule reasoning
            rule_description = rule_decision.get('rule_description', 'Rule triggered')
            reasoning_parts.append(f"Rule: {rule_description}")
            
            # Add ML insights if confidence is high enough
            if ml_prediction.confidence > 0.5:
                ml_insights = []
                
                for metric, value in ml_prediction.predicted_performance.items():
                    if value > 0:
                        ml_insights.append(f"{metric}: {value:.3f}")
                
                if ml_insights:
                    reasoning_parts.append(f"ML predicts: {', '.join(ml_insights)}")
            
            # Add confidence level
            confidence_level = "high" if combined_confidence > self.confidence_thresholds['high'] else \
                             "medium" if combined_confidence > self.confidence_thresholds['medium'] else "low"
            reasoning_parts.append(f"Confidence: {confidence_level} ({combined_confidence:.2f})")
            
            return " | ".join(reasoning_parts)
            
        except Exception as e:
            logger.error(f"Error generating reasoning: {str(e)}")
            return "Decision based on available data"
    
    def _adjust_priority_by_confidence(self, base_priority: int, confidence: float) -> int:
        """
        Adjust decision priority based on confidence
        
        Args:
            base_priority: Original priority from rule
            confidence: Decision confidence
            
        Returns:
            Adjusted priority
        """
        try:
            # Higher confidence = higher priority (lower number)
            if confidence > self.confidence_thresholds['high']:
                return max(1, base_priority - 1)
            elif confidence < self.confidence_thresholds['low']:
                return min(5, base_priority + 1)
            else:
                return base_priority
                
        except Exception:
            return base_priority
    
    def _generate_ml_based_decisions(
        self,
        entity_info: Dict[str, Any],
        ml_prediction: MLPrediction,
        entity_type: str
    ) -> List[OptimizationDecision]:
        """
        Generate decisions purely based on ML predictions when no rules trigger
        
        Args:
            entity_info: Entity information
            ml_prediction: ML prediction
            entity_type: Type of entity
            
        Returns:
            List of ML-based decisions
        """
        try:
            decisions = []
            
            if ml_prediction.confidence < 0.6:
                return decisions
            
            predicted_performance = ml_prediction.predicted_performance
            current_metrics = entity_info.get('metrics')
            
            if not current_metrics or not predicted_performance:
                return decisions
            
            # Generate decisions based on performance predictions
            
            # CTR-based decisions
            predicted_ctr = predicted_performance.get('predicted_ctr', 0)
            current_ctr = getattr(current_metrics, 'ctr', 0)
            
            if predicted_ctr > current_ctr * 1.2 and entity_type in ['ad_group', 'keyword']:
                # Predicted CTR is significantly higher - increase bid
                decision = OptimizationDecision(
                    entity_type=entity_type,
                    entity_id=entity_info['id'],
                    action=OptimizationAction.INCREASE_BID,
                    current_value=entity_info.get('cpc_bid_micros', 0) / 1_000_000,
                    recommended_value=entity_info.get('cpc_bid_micros', 0) / 1_000_000 * 1.1,
                    confidence=ml_prediction.confidence * 0.8,  # Slightly lower for ML-only decisions
                    reasoning=f"ML predicts CTR improvement: {predicted_ctr:.3f} vs current {current_ctr:.3f}",
                    priority=3
                )
                decisions.append(decision)
            
            # Conversion rate-based decisions
            predicted_conv_rate = predicted_performance.get('predicted_conversion_rate', 0)
            current_conv_rate = getattr(current_metrics, 'conversion_rate', 0)
            
            if predicted_conv_rate > current_conv_rate * 1.3:
                # High predicted conversion rate - consider budget increase for campaigns
                if entity_type == 'campaign':
                    decision = OptimizationDecision(
                        entity_type=entity_type,
                        entity_id=entity_info['id'],
                        action=OptimizationAction.INCREASE_BUDGET,
                        current_value=entity_info.get('budget_amount', 0),
                        recommended_value=entity_info.get('budget_amount', 0) * 1.15,
                        confidence=ml_prediction.confidence * 0.8,
                        reasoning=f"ML predicts conversion rate improvement: {predicted_conv_rate:.3f}",
                        priority=3
                    )
                    decisions.append(decision)
            
            return decisions
            
        except Exception as e:
            logger.error(f"Error generating ML-based decisions: {str(e)}")
            return []
    
    def is_configured(self) -> bool:
        """Check if decision matrix is properly configured"""
        return (
            hasattr(self, 'weights') and
            hasattr(self, 'confidence_thresholds') and
            hasattr(self, 'risk_tolerance')
        )
    
    def update_configuration(self, config: Dict[str, Any]):
        """
        Update decision matrix configuration
        
        Args:
            config: New configuration
        """
        try:
            # Update weights
            if 'weights' in config:
                weights_config = config['weights']
                self.weights = DecisionWeight(
                    rule_based=weights_config.get('rule_based', self.weights.rule_based),
                    ml_prediction=weights_config.get('ml_prediction', self.weights.ml_prediction),
                    historical_performance=weights_config.get('historical_performance', self.weights.historical_performance)
                )
            
            # Update confidence thresholds
            if 'confidence_thresholds' in config:
                self.confidence_thresholds.update(config['confidence_thresholds'])
            
            # Update risk tolerance
            if 'risk_tolerance' in config:
                self.risk_tolerance = config['risk_tolerance']
            
            logger.info("Decision matrix configuration updated")
            
        except Exception as e:
            logger.error(f"Error updating decision matrix configuration: {str(e)}")
    
    def get_configuration(self) -> Dict[str, Any]:
        """
        Get current configuration
        
        Returns:
            Current configuration dictionary
        """
        return {
            'weights': {
                'rule_based': self.weights.rule_based,
                'ml_prediction': self.weights.ml_prediction,
                'historical_performance': self.weights.historical_performance
            },
            'confidence_thresholds': self.confidence_thresholds,
            'risk_tolerance': self.risk_tolerance
        }