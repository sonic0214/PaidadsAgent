"""
Rule-based Optimization Engine

Implements configurable business rules for Google Ads optimization.
"""

import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
import re
from datetime import datetime

from ..data.metrics import PerformanceMetrics

logger = logging.getLogger(__name__)


class RuleCondition(Enum):
    """Rule condition types"""
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    GREATER_THAN_OR_EQUAL = "gte"
    LESS_THAN_OR_EQUAL = "lte"
    EQUALS = "eq"
    NOT_EQUALS = "ne"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    REGEX_MATCH = "regex"


@dataclass
class RuleConditionSpec:
    """Specification for a rule condition"""
    field: str
    condition: RuleCondition
    value: Any
    weight: float = 1.0


@dataclass
class RuleAction:
    """Action to take when rule is triggered"""
    action_type: str
    parameters: Dict[str, Any]
    confidence: float = 0.8


@dataclass
class OptimizationRule:
    """Complete optimization rule"""
    name: str
    description: str
    entity_type: str  # campaign, ad_group, keyword
    conditions: List[RuleConditionSpec]
    actions: List[RuleAction]
    priority: int = 3
    enabled: bool = True
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()


class RuleEngine:
    """
    Rule-based optimization engine
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize rule engine
        
        Args:
            config: Rule configuration
        """
        self.config = config
        self.rules: Dict[str, OptimizationRule] = {}
        self.active_rules: List[str] = []
        
        # Load default rules
        self._load_default_rules()
        
        # Load custom rules from config
        self._load_custom_rules(config.get('custom_rules', []))
        
        logger.info(f"Rule engine initialized with {len(self.rules)} rules")
    
    def evaluate_campaign_rules(self, campaign_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Evaluate rules for a campaign
        
        Args:
            campaign_info: Campaign data
            
        Returns:
            List of triggered rule actions
        """
        try:
            triggered_actions = []
            
            for rule_name, rule in self.rules.items():
                if rule.entity_type != 'campaign' or not rule.enabled:
                    continue
                
                if self._evaluate_rule(rule, campaign_info):
                    logger.debug(f"Rule '{rule_name}' triggered for campaign {campaign_info.get('id')}")
                    
                    for action in rule.actions:
                        triggered_actions.append({
                            'rule_name': rule_name,
                            'rule_description': rule.description,
                            'action_type': action.action_type,
                            'parameters': action.parameters,
                            'confidence': action.confidence,
                            'priority': rule.priority
                        })
            
            return triggered_actions
            
        except Exception as e:
            logger.error(f"Error evaluating campaign rules: {str(e)}")
            return []
    
    def evaluate_ad_group_rules(self, ad_group_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Evaluate rules for an ad group
        
        Args:
            ad_group_info: Ad group data
            
        Returns:
            List of triggered rule actions
        """
        try:
            triggered_actions = []
            
            for rule_name, rule in self.rules.items():
                if rule.entity_type != 'ad_group' or not rule.enabled:
                    continue
                
                if self._evaluate_rule(rule, ad_group_info):
                    logger.debug(f"Rule '{rule_name}' triggered for ad group {ad_group_info.get('id')}")
                    
                    for action in rule.actions:
                        triggered_actions.append({
                            'rule_name': rule_name,
                            'rule_description': rule.description,
                            'action_type': action.action_type,
                            'parameters': action.parameters,
                            'confidence': action.confidence,
                            'priority': rule.priority
                        })
            
            return triggered_actions
            
        except Exception as e:
            logger.error(f"Error evaluating ad group rules: {str(e)}")
            return []
    
    def evaluate_keyword_rules(self, keyword_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Evaluate rules for a keyword
        
        Args:
            keyword_info: Keyword data
            
        Returns:
            List of triggered rule actions
        """
        try:
            triggered_actions = []
            
            for rule_name, rule in self.rules.items():
                if rule.entity_type != 'keyword' or not rule.enabled:
                    continue
                
                if self._evaluate_rule(rule, keyword_info):
                    logger.debug(f"Rule '{rule_name}' triggered for keyword {keyword_info.get('id')}")
                    
                    for action in rule.actions:
                        triggered_actions.append({
                            'rule_name': rule_name,
                            'rule_description': rule.description,
                            'action_type': action.action_type,
                            'parameters': action.parameters,
                            'confidence': action.confidence,
                            'priority': rule.priority
                        })
            
            return triggered_actions
            
        except Exception as e:
            logger.error(f"Error evaluating keyword rules: {str(e)}")
            return []
    
    def _evaluate_rule(self, rule: OptimizationRule, entity_info: Dict[str, Any]) -> bool:
        """
        Evaluate if a rule should trigger for an entity
        
        Args:
            rule: Rule to evaluate
            entity_info: Entity data
            
        Returns:
            True if rule should trigger
        """
        try:
            # All conditions must be met (AND logic)
            for condition_spec in rule.conditions:
                if not self._evaluate_condition(condition_spec, entity_info):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error evaluating rule {rule.name}: {str(e)}")
            return False
    
    def _evaluate_condition(self, condition: RuleConditionSpec, entity_info: Dict[str, Any]) -> bool:
        """
        Evaluate a single condition
        
        Args:
            condition: Condition to evaluate
            entity_info: Entity data
            
        Returns:
            True if condition is met
        """
        try:
            # Get field value from entity info
            field_value = self._get_field_value(condition.field, entity_info)
            
            if field_value is None:
                return False
            
            # Evaluate condition
            if condition.condition == RuleCondition.GREATER_THAN:
                return field_value > condition.value
            elif condition.condition == RuleCondition.LESS_THAN:
                return field_value < condition.value
            elif condition.condition == RuleCondition.GREATER_THAN_OR_EQUAL:
                return field_value >= condition.value
            elif condition.condition == RuleCondition.LESS_THAN_OR_EQUAL:
                return field_value <= condition.value
            elif condition.condition == RuleCondition.EQUALS:
                return field_value == condition.value
            elif condition.condition == RuleCondition.NOT_EQUALS:
                return field_value != condition.value
            elif condition.condition == RuleCondition.CONTAINS:
                return condition.value.lower() in str(field_value).lower()
            elif condition.condition == RuleCondition.NOT_CONTAINS:
                return condition.value.lower() not in str(field_value).lower()
            elif condition.condition == RuleCondition.REGEX_MATCH:
                return bool(re.search(condition.value, str(field_value)))
            
            return False
            
        except Exception as e:
            logger.error(f"Error evaluating condition {condition.field}: {str(e)}")
            return False
    
    def _get_field_value(self, field_path: str, entity_info: Dict[str, Any]) -> Any:
        """
        Get field value from entity info using dot notation
        
        Args:
            field_path: Field path (e.g., 'metrics.ctr', 'status')
            entity_info: Entity data
            
        Returns:
            Field value or None
        """
        try:
            # Handle nested field paths
            parts = field_path.split('.')
            value = entity_info
            
            for part in parts:
                if isinstance(value, dict):
                    value = value.get(part)
                elif hasattr(value, part):
                    value = getattr(value, part)
                else:
                    return None
            
            return value
            
        except Exception as e:
            logger.error(f"Error getting field value {field_path}: {str(e)}")
            return None
    
    def _load_default_rules(self):
        """Load default optimization rules"""
        try:
            # Campaign Rules
            
            # Pause low-performing campaigns
            self.rules['pause_low_performing_campaigns'] = OptimizationRule(
                name='pause_low_performing_campaigns',
                description='Pause campaigns with high cost and no conversions',
                entity_type='campaign',
                conditions=[
                    RuleConditionSpec('metrics.cost', RuleCondition.GREATER_THAN, 100),
                    RuleConditionSpec('metrics.conversions', RuleCondition.EQUALS, 0),
                    RuleConditionSpec('metrics.clicks', RuleCondition.GREATER_THAN, 50)
                ],
                actions=[
                    RuleAction('pause_campaign', {}, confidence=0.9)
                ],
                priority=1
            )
            
            # Increase budget for high-performing campaigns
            self.rules['increase_budget_high_roas'] = OptimizationRule(
                name='increase_budget_high_roas',
                description='Increase budget for campaigns with high ROAS',
                entity_type='campaign',
                conditions=[
                    RuleConditionSpec('metrics.roas', RuleCondition.GREATER_THAN, 4.0),
                    RuleConditionSpec('metrics.cost', RuleCondition.GREATER_THAN, 50)
                ],
                actions=[
                    RuleAction('increase_budget', {'multiplier': 1.2}, confidence=0.8)
                ],
                priority=2
            )
            
            # Ad Group Rules
            
            # Pause ad groups with low CTR
            self.rules['pause_low_ctr_ad_groups'] = OptimizationRule(
                name='pause_low_ctr_ad_groups',
                description='Pause ad groups with consistently low CTR',
                entity_type='ad_group',
                conditions=[
                    RuleConditionSpec('metrics.ctr', RuleCondition.LESS_THAN, 0.005),
                    RuleConditionSpec('metrics.impressions', RuleCondition.GREATER_THAN, 1000)
                ],
                actions=[
                    RuleAction('pause_ad_group', {}, confidence=0.7)
                ],
                priority=3
            )
            
            # Increase bids for high-converting ad groups
            self.rules['increase_bids_high_conversion'] = OptimizationRule(
                name='increase_bids_high_conversion',
                description='Increase bids for ad groups with high conversion rates',
                entity_type='ad_group',
                conditions=[
                    RuleConditionSpec('metrics.conversion_rate', RuleCondition.GREATER_THAN, 0.05),
                    RuleConditionSpec('metrics.clicks', RuleCondition.GREATER_THAN, 20)
                ],
                actions=[
                    RuleAction('increase_bid', {'multiplier': 1.15}, confidence=0.8)
                ],
                priority=2
            )
            
            # Keyword Rules
            
            # Pause expensive non-converting keywords
            self.rules['pause_expensive_keywords'] = OptimizationRule(
                name='pause_expensive_keywords',
                description='Pause keywords with high cost and no conversions',
                entity_type='keyword',
                conditions=[
                    RuleConditionSpec('metrics.cost', RuleCondition.GREATER_THAN, 50),
                    RuleConditionSpec('metrics.conversions', RuleCondition.EQUALS, 0),
                    RuleConditionSpec('metrics.clicks', RuleCondition.GREATER_THAN, 10)
                ],
                actions=[
                    RuleAction('pause_keyword', {}, confidence=0.9)
                ],
                priority=1
            )
            
            # Increase bids for high-quality keywords
            self.rules['increase_bids_high_quality'] = OptimizationRule(
                name='increase_bids_high_quality',
                description='Increase bids for keywords with high quality scores and good performance',
                entity_type='keyword',
                conditions=[
                    RuleConditionSpec('quality_score', RuleCondition.GREATER_THAN_OR_EQUAL, 7),
                    RuleConditionSpec('metrics.conversion_rate', RuleCondition.GREATER_THAN, 0.03),
                    RuleConditionSpec('search_impression_share', RuleCondition.LESS_THAN, 0.8)
                ],
                actions=[
                    RuleAction('increase_bid', {'multiplier': 1.1}, confidence=0.8)
                ],
                priority=2
            )
            
            # Decrease bids for low-quality keywords
            self.rules['decrease_bids_low_quality'] = OptimizationRule(
                name='decrease_bids_low_quality',
                description='Decrease bids for keywords with low quality scores',
                entity_type='keyword',
                conditions=[
                    RuleConditionSpec('quality_score', RuleCondition.LESS_THAN, 4),
                    RuleConditionSpec('metrics.impressions', RuleCondition.GREATER_THAN, 100)
                ],
                actions=[
                    RuleAction('decrease_bid', {'multiplier': 0.9}, confidence=0.7)
                ],
                priority=3
            )
            
            logger.info("Default rules loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading default rules: {str(e)}")
    
    def _load_custom_rules(self, custom_rules_config: List[Dict[str, Any]]):
        """
        Load custom rules from configuration
        
        Args:
            custom_rules_config: List of custom rule configurations
        """
        try:
            for rule_config in custom_rules_config:
                rule = self._parse_rule_config(rule_config)
                if rule:
                    self.rules[rule.name] = rule
                    logger.info(f"Loaded custom rule: {rule.name}")
            
        except Exception as e:
            logger.error(f"Error loading custom rules: {str(e)}")
    
    def _parse_rule_config(self, config: Dict[str, Any]) -> Optional[OptimizationRule]:
        """
        Parse rule configuration into OptimizationRule object
        
        Args:
            config: Rule configuration
            
        Returns:
            OptimizationRule or None
        """
        try:
            conditions = []
            for cond_config in config.get('conditions', []):
                condition = RuleConditionSpec(
                    field=cond_config['field'],
                    condition=RuleCondition(cond_config['condition']),
                    value=cond_config['value'],
                    weight=cond_config.get('weight', 1.0)
                )
                conditions.append(condition)
            
            actions = []
            for action_config in config.get('actions', []):
                action = RuleAction(
                    action_type=action_config['action_type'],
                    parameters=action_config.get('parameters', {}),
                    confidence=action_config.get('confidence', 0.8)
                )
                actions.append(action)
            
            rule = OptimizationRule(
                name=config['name'],
                description=config.get('description', ''),
                entity_type=config['entity_type'],
                conditions=conditions,
                actions=actions,
                priority=config.get('priority', 3),
                enabled=config.get('enabled', True)
            )
            
            return rule
            
        except Exception as e:
            logger.error(f"Error parsing rule config: {str(e)}")
            return None
    
    def add_rule(self, rule: OptimizationRule):
        """
        Add a new rule to the engine
        
        Args:
            rule: Rule to add
        """
        self.rules[rule.name] = rule
        if rule.enabled:
            self.active_rules.append(rule.name)
        logger.info(f"Added rule: {rule.name}")
    
    def enable_rule(self, rule_name: str):
        """
        Enable a rule
        
        Args:
            rule_name: Name of rule to enable
        """
        if rule_name in self.rules:
            self.rules[rule_name].enabled = True
            if rule_name not in self.active_rules:
                self.active_rules.append(rule_name)
            logger.info(f"Enabled rule: {rule_name}")
    
    def disable_rule(self, rule_name: str):
        """
        Disable a rule
        
        Args:
            rule_name: Name of rule to disable
        """
        if rule_name in self.rules:
            self.rules[rule_name].enabled = False
            if rule_name in self.active_rules:
                self.active_rules.remove(rule_name)
            logger.info(f"Disabled rule: {rule_name}")
    
    def update_with_outcome(self, decision_record: Dict[str, Any]):
        """
        Update rules based on decision outcomes
        
        Args:
            decision_record: Record of decision and outcome
        """
        try:
            # This could be used to adjust rule confidence or parameters
            # based on actual outcomes - implementation would depend on
            # specific learning strategy
            
            decision = decision_record['decision']
            success = decision_record['success']
            
            # Find rules that triggered this decision
            # and adjust their confidence if needed
            # This is a placeholder for more sophisticated learning
            
            if not success:
                logger.info(f"Decision failed for {decision.entity_id}, considering rule adjustments")
            
        except Exception as e:
            logger.error(f"Error updating rules with outcome: {str(e)}")
    
    def get_rule_stats(self) -> Dict[str, Any]:
        """
        Get statistics about rule performance
        
        Returns:
            Rule statistics
        """
        try:
            stats = {
                'total_rules': len(self.rules),
                'active_rules': len(self.active_rules),
                'rules_by_type': {},
                'rules_by_priority': {}
            }
            
            for rule in self.rules.values():
                # Count by entity type
                if rule.entity_type not in stats['rules_by_type']:
                    stats['rules_by_type'][rule.entity_type] = 0
                stats['rules_by_type'][rule.entity_type] += 1
                
                # Count by priority
                if rule.priority not in stats['rules_by_priority']:
                    stats['rules_by_priority'][rule.priority] = 0
                stats['rules_by_priority'][rule.priority] += 1
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting rule stats: {str(e)}")
            return {}