"""
Workflow State Machine

Manages the optimization workflow lifecycle and state transitions.
"""

import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import asyncio

logger = logging.getLogger(__name__)


class WorkflowState(Enum):
    """Workflow states"""
    IDLE = "idle"
    COLLECTING_DATA = "collecting_data"
    ANALYZING = "analyzing"
    GENERATING_DECISIONS = "generating_decisions"
    EXECUTING_DECISIONS = "executing_decisions"
    MONITORING = "monitoring"
    ERROR = "error"
    PAUSED = "paused"


class WorkflowEvent(Enum):
    """Workflow events that trigger state transitions"""
    START_OPTIMIZATION = "start_optimization"
    DATA_COLLECTION_COMPLETE = "data_collection_complete"
    ANALYSIS_COMPLETE = "analysis_complete"
    DECISIONS_GENERATED = "decisions_generated"
    DECISIONS_EXECUTED = "decisions_executed"
    MONITORING_COMPLETE = "monitoring_complete"
    ERROR_OCCURRED = "error_occurred"
    PAUSE_REQUEST = "pause_request"
    RESUME_REQUEST = "resume_request"
    RESET_REQUEST = "reset_request"


@dataclass
class WorkflowContext:
    """Context data for workflow execution"""
    customer_id: str
    campaign_ids: Optional[List[str]] = None
    optimization_type: str = "full"  # full, budget_only, bid_only
    start_time: datetime = None
    last_execution: datetime = None
    execution_count: int = 0
    error_count: int = 0
    collected_data: Dict[str, Any] = None
    generated_decisions: List = None
    executed_decisions: List = None
    performance_results: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.start_time is None:
            self.start_time = datetime.utcnow()
        if self.collected_data is None:
            self.collected_data = {}
        if self.generated_decisions is None:
            self.generated_decisions = []
        if self.executed_decisions is None:
            self.executed_decisions = []
        if self.performance_results is None:
            self.performance_results = {}


@dataclass
class StateTransition:
    """Defines a state transition"""
    from_state: WorkflowState
    event: WorkflowEvent
    to_state: WorkflowState
    condition: Optional[Callable] = None
    action: Optional[Callable] = None


class WorkflowStateMachine:
    """
    State machine for managing optimization workflow
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize workflow state machine
        
        Args:
            config: Workflow configuration
        """
        self.config = config
        self.current_state = WorkflowState.IDLE
        self.context = None
        self.transitions: Dict[tuple, StateTransition] = {}
        self.state_handlers: Dict[WorkflowState, Callable] = {}
        
        # Event queue for asynchronous processing
        self.event_queue = asyncio.Queue()
        self.running = False
        
        # Workflow statistics
        self.stats = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'total_decisions_generated': 0,
            'total_decisions_executed': 0,
            'average_execution_time': 0,
            'last_execution_time': None
        }
        
        # Setup transitions and handlers
        self._setup_transitions()
        self._setup_state_handlers()
        
        logger.info("Workflow state machine initialized")
    
    def _setup_transitions(self):
        """Setup valid state transitions"""
        transitions = [
            # From IDLE
            StateTransition(WorkflowState.IDLE, WorkflowEvent.START_OPTIMIZATION, 
                          WorkflowState.COLLECTING_DATA),
            
            # From COLLECTING_DATA
            StateTransition(WorkflowState.COLLECTING_DATA, WorkflowEvent.DATA_COLLECTION_COMPLETE,
                          WorkflowState.ANALYZING),
            StateTransition(WorkflowState.COLLECTING_DATA, WorkflowEvent.ERROR_OCCURRED,
                          WorkflowState.ERROR),
            
            # From ANALYZING
            StateTransition(WorkflowState.ANALYZING, WorkflowEvent.ANALYSIS_COMPLETE,
                          WorkflowState.GENERATING_DECISIONS),
            StateTransition(WorkflowState.ANALYZING, WorkflowEvent.ERROR_OCCURRED,
                          WorkflowState.ERROR),
            
            # From GENERATING_DECISIONS
            StateTransition(WorkflowState.GENERATING_DECISIONS, WorkflowEvent.DECISIONS_GENERATED,
                          WorkflowState.EXECUTING_DECISIONS),
            StateTransition(WorkflowState.GENERATING_DECISIONS, WorkflowEvent.ERROR_OCCURRED,
                          WorkflowState.ERROR),
            
            # From EXECUTING_DECISIONS
            StateTransition(WorkflowState.EXECUTING_DECISIONS, WorkflowEvent.DECISIONS_EXECUTED,
                          WorkflowState.MONITORING),
            StateTransition(WorkflowState.EXECUTING_DECISIONS, WorkflowEvent.ERROR_OCCURRED,
                          WorkflowState.ERROR),
            
            # From MONITORING
            StateTransition(WorkflowState.MONITORING, WorkflowEvent.MONITORING_COMPLETE,
                          WorkflowState.IDLE),
            StateTransition(WorkflowState.MONITORING, WorkflowEvent.ERROR_OCCURRED,
                          WorkflowState.ERROR),
            
            # From ERROR
            StateTransition(WorkflowState.ERROR, WorkflowEvent.RESET_REQUEST,
                          WorkflowState.IDLE),
            
            # Pause/Resume from any state
            StateTransition(WorkflowState.COLLECTING_DATA, WorkflowEvent.PAUSE_REQUEST,
                          WorkflowState.PAUSED),
            StateTransition(WorkflowState.ANALYZING, WorkflowEvent.PAUSE_REQUEST,
                          WorkflowState.PAUSED),
            StateTransition(WorkflowState.GENERATING_DECISIONS, WorkflowEvent.PAUSE_REQUEST,
                          WorkflowState.PAUSED),
            StateTransition(WorkflowState.EXECUTING_DECISIONS, WorkflowEvent.PAUSE_REQUEST,
                          WorkflowState.PAUSED),
            StateTransition(WorkflowState.MONITORING, WorkflowEvent.PAUSE_REQUEST,
                          WorkflowState.PAUSED),
            
            StateTransition(WorkflowState.PAUSED, WorkflowEvent.RESUME_REQUEST,
                          WorkflowState.IDLE),
            StateTransition(WorkflowState.PAUSED, WorkflowEvent.RESET_REQUEST,
                          WorkflowState.IDLE),
        ]
        
        for transition in transitions:
            key = (transition.from_state, transition.event)
            self.transitions[key] = transition
    
    def _setup_state_handlers(self):
        """Setup handlers for each state"""
        self.state_handlers = {
            WorkflowState.IDLE: self._handle_idle,
            WorkflowState.COLLECTING_DATA: self._handle_collecting_data,
            WorkflowState.ANALYZING: self._handle_analyzing,
            WorkflowState.GENERATING_DECISIONS: self._handle_generating_decisions,
            WorkflowState.EXECUTING_DECISIONS: self._handle_executing_decisions,
            WorkflowState.MONITORING: self._handle_monitoring,
            WorkflowState.ERROR: self._handle_error,
            WorkflowState.PAUSED: self._handle_paused,
        }
    
    async def start_optimization(self, context: WorkflowContext) -> bool:
        """
        Start optimization workflow
        
        Args:
            context: Workflow context
            
        Returns:
            True if started successfully
        """
        try:
            if self.current_state != WorkflowState.IDLE:
                logger.warning(f"Cannot start optimization from state: {self.current_state}")
                return False
            
            self.context = context
            self.running = True
            
            # Start the workflow processing loop
            asyncio.create_task(self._process_workflow())
            
            # Trigger start event
            await self._trigger_event(WorkflowEvent.START_OPTIMIZATION)
            
            logger.info(f"Optimization workflow started for customer: {context.customer_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error starting optimization workflow: {str(e)}")
            await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
            return False
    
    async def pause_workflow(self) -> bool:
        """
        Pause the workflow
        
        Returns:
            True if paused successfully
        """
        try:
            if self.current_state in [WorkflowState.IDLE, WorkflowState.PAUSED, WorkflowState.ERROR]:
                logger.warning(f"Cannot pause from state: {self.current_state}")
                return False
            
            await self._trigger_event(WorkflowEvent.PAUSE_REQUEST)
            logger.info("Workflow paused")
            return True
            
        except Exception as e:
            logger.error(f"Error pausing workflow: {str(e)}")
            return False
    
    async def resume_workflow(self) -> bool:
        """
        Resume the workflow
        
        Returns:
            True if resumed successfully
        """
        try:
            if self.current_state != WorkflowState.PAUSED:
                logger.warning(f"Cannot resume from state: {self.current_state}")
                return False
            
            await self._trigger_event(WorkflowEvent.RESUME_REQUEST)
            logger.info("Workflow resumed")
            return True
            
        except Exception as e:
            logger.error(f"Error resuming workflow: {str(e)}")
            return False
    
    async def reset_workflow(self) -> bool:
        """
        Reset the workflow to IDLE state
        
        Returns:
            True if reset successfully
        """
        try:
            await self._trigger_event(WorkflowEvent.RESET_REQUEST)
            self.context = None
            logger.info("Workflow reset")
            return True
            
        except Exception as e:
            logger.error(f"Error resetting workflow: {str(e)}")
            return False
    
    async def _trigger_event(self, event: WorkflowEvent):
        """
        Trigger a workflow event
        
        Args:
            event: Event to trigger
        """
        await self.event_queue.put(event)
    
    async def _process_workflow(self):
        """Main workflow processing loop"""
        try:
            while self.running:
                try:
                    # Wait for next event
                    event = await asyncio.wait_for(self.event_queue.get(), timeout=1.0)
                    
                    # Process the event
                    await self._handle_event(event)
                    
                except asyncio.TimeoutError:
                    # No event received, continue
                    continue
                except Exception as e:
                    logger.error(f"Error processing workflow event: {str(e)}")
                    await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
                    
        except Exception as e:
            logger.error(f"Error in workflow processing loop: {str(e)}")
            self.running = False
    
    async def _handle_event(self, event: WorkflowEvent):
        """
        Handle workflow event and transition state
        
        Args:
            event: Event to handle
        """
        try:
            # Find valid transition
            transition_key = (self.current_state, event)
            
            if transition_key not in self.transitions:
                logger.warning(f"No transition from {self.current_state} on {event}")
                return
            
            transition = self.transitions[transition_key]
            
            # Check transition condition if exists
            if transition.condition and not transition.condition(self.context):
                logger.debug(f"Transition condition not met for {transition_key}")
                return
            
            # Execute transition action if exists
            if transition.action:
                await transition.action(self.context)
            
            # Change state
            old_state = self.current_state
            self.current_state = transition.to_state
            
            logger.debug(f"State transition: {old_state} -> {self.current_state} on {event}")
            
            # Execute state handler
            if self.current_state in self.state_handlers:
                await self.state_handlers[self.current_state]()
            
        except Exception as e:
            logger.error(f"Error handling event {event}: {str(e)}")
            await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
    
    # State Handlers
    
    async def _handle_idle(self):
        """Handle IDLE state"""
        # Workflow is idle, waiting for next optimization cycle
        pass
    
    async def _handle_collecting_data(self):
        """Handle COLLECTING_DATA state"""
        try:
            logger.info("Starting data collection")
            
            # Simulate data collection (would be replaced with actual data collector)
            await asyncio.sleep(1)  # Simulate collection time
            
            # Update context with collected data
            self.context.collected_data = {
                'campaigns': [],
                'ad_groups': [],
                'keywords': [],
                'collection_timestamp': datetime.utcnow()
            }
            
            await self._trigger_event(WorkflowEvent.DATA_COLLECTION_COMPLETE)
            
        except Exception as e:
            logger.error(f"Error in data collection: {str(e)}")
            await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
    
    async def _handle_analyzing(self):
        """Handle ANALYZING state"""
        try:
            logger.info("Starting data analysis")
            
            # Simulate analysis
            await asyncio.sleep(0.5)
            
            # Analysis would process the collected data
            if not self.context.collected_data:
                raise ValueError("No data to analyze")
            
            await self._trigger_event(WorkflowEvent.ANALYSIS_COMPLETE)
            
        except Exception as e:
            logger.error(f"Error in analysis: {str(e)}")
            await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
    
    async def _handle_generating_decisions(self):
        """Handle GENERATING_DECISIONS state"""
        try:
            logger.info("Generating optimization decisions")
            
            # Simulate decision generation
            await asyncio.sleep(0.5)
            
            # Generate decisions based on analysis
            self.context.generated_decisions = [
                # Simulated decisions
                {'entity_type': 'campaign', 'entity_id': '123', 'action': 'increase_budget'},
                {'entity_type': 'keyword', 'entity_id': '456', 'action': 'increase_bid'},
            ]
            
            self.stats['total_decisions_generated'] += len(self.context.generated_decisions)
            
            await self._trigger_event(WorkflowEvent.DECISIONS_GENERATED)
            
        except Exception as e:
            logger.error(f"Error generating decisions: {str(e)}")
            await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
    
    async def _handle_executing_decisions(self):
        """Handle EXECUTING_DECISIONS state"""
        try:
            logger.info("Executing optimization decisions")
            
            # Simulate decision execution
            await asyncio.sleep(1.0)
            
            if not self.context.generated_decisions:
                logger.warning("No decisions to execute")
                await self._trigger_event(WorkflowEvent.DECISIONS_EXECUTED)
                return
            
            # Execute decisions (simulation)
            executed_count = 0
            for decision in self.context.generated_decisions:
                # Simulate execution
                self.context.executed_decisions.append({
                    **decision,
                    'executed_at': datetime.utcnow(),
                    'status': 'completed'
                })
                executed_count += 1
            
            self.stats['total_decisions_executed'] += executed_count
            logger.info(f"Executed {executed_count} decisions")
            
            await self._trigger_event(WorkflowEvent.DECISIONS_EXECUTED)
            
        except Exception as e:
            logger.error(f"Error executing decisions: {str(e)}")
            await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
    
    async def _handle_monitoring(self):
        """Handle MONITORING state"""
        try:
            logger.info("Monitoring decision outcomes")
            
            # Simulate monitoring period
            monitoring_duration = self.config.get('monitoring_duration_seconds', 5)
            await asyncio.sleep(monitoring_duration)
            
            # Update statistics
            self.context.execution_count += 1
            self.stats['total_executions'] += 1
            self.stats['last_execution_time'] = datetime.utcnow()
            
            # Calculate execution time
            if self.context.start_time:
                execution_time = (datetime.utcnow() - self.context.start_time).total_seconds()
                self._update_average_execution_time(execution_time)
            
            self.stats['successful_executions'] += 1
            
            logger.info("Monitoring complete")
            
            await self._trigger_event(WorkflowEvent.MONITORING_COMPLETE)
            
        except Exception as e:
            logger.error(f"Error in monitoring: {str(e)}")
            await self._trigger_event(WorkflowEvent.ERROR_OCCURRED)
    
    async def _handle_error(self):
        """Handle ERROR state"""
        logger.error("Workflow in error state")
        
        if self.context:
            self.context.error_count += 1
        
        self.stats['failed_executions'] += 1
        
        # Auto-reset after error if configured
        if self.config.get('auto_reset_on_error', True):
            await asyncio.sleep(5)  # Wait before reset
            await self._trigger_event(WorkflowEvent.RESET_REQUEST)
    
    async def _handle_paused(self):
        """Handle PAUSED state"""
        logger.info("Workflow paused")
        # Workflow is paused, waiting for resume
    
    def _update_average_execution_time(self, execution_time: float):
        """Update average execution time"""
        current_avg = self.stats['average_execution_time']
        total_executions = self.stats['total_executions']
        
        if total_executions == 1:
            self.stats['average_execution_time'] = execution_time
        else:
            # Rolling average
            self.stats['average_execution_time'] = (
                (current_avg * (total_executions - 1) + execution_time) / total_executions
            )
    
    def get_state(self) -> WorkflowState:
        """Get current workflow state"""
        return self.current_state
    
    def get_context(self) -> Optional[WorkflowContext]:
        """Get current workflow context"""
        return self.context
    
    def get_stats(self) -> Dict[str, Any]:
        """Get workflow statistics"""
        return {
            **self.stats,
            'current_state': self.current_state.value,
            'running': self.running,
            'context_available': self.context is not None
        }
    
    def stop(self):
        """Stop the workflow state machine"""
        self.running = False
        logger.info("Workflow state machine stopped")