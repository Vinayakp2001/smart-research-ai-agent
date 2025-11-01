"""Workflow execution engine for orchestrating multi-step workflows."""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Set, Callable
from datetime import datetime
import uuid
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

import sys
import os
# Add src to path for absolute imports
if 'src' not in sys.path:
    src_path = os.path.join(os.path.dirname(os.path.dirname(__file__)))
    sys.path.insert(0, src_path)

from workflow.models import WorkflowPlan, WorkflowStep, WorkflowStatus, StepType, WorkflowResult
from llm.base import BaseLLM

logger = logging.getLogger(__name__)


class WorkflowExecutor:
    """Executes workflow plans with dependency management and parallel execution."""
    
    def __init__(self, tool_executor: Callable, llm_provider: Optional[BaseLLM] = None):
        """
        Initialize the workflow executor.
        
        Args:
            tool_executor: Function to execute individual tools (async or sync)
            llm_provider: LLM provider for analysis steps
        """
        self.tool_executor = tool_executor
        self.llm = llm_provider
        self.execution_history: List[Dict[str, Any]] = []
        
        # Execution configuration
        self.max_parallel_steps = 5
        self.step_timeout_buffer = 5  # Extra seconds added to step timeouts
        self.enable_parallel_execution = True
        self.enable_step_retry = True
        
        # Runtime state
        self._active_workflows: Dict[str, WorkflowPlan] = {}
        self._execution_lock = threading.Lock()
        self._thread_pool = ThreadPoolExecutor(max_workers=self.max_parallel_steps)
    
    async def execute_workflow(self, workflow_plan: WorkflowPlan, 
                             context: Optional[Dict[str, Any]] = None) -> WorkflowResult:
        """
        Execute a complete workflow plan.
        
        Args:
            workflow_plan: The workflow plan to execute
            context: Additional context for execution
            
        Returns:
            WorkflowResult: Results of workflow execution
        """
        logger.info(f"Starting workflow execution: {workflow_plan.name}")
        
        # Initialize workflow state
        workflow_plan.status = WorkflowStatus.RUNNING
        workflow_plan.start_time = datetime.now()
        
        # Track active workflow
        with self._execution_lock:
            self._active_workflows[workflow_plan.id] = workflow_plan
        
        try:
            # Execute workflow steps
            result = await self._execute_workflow_steps(workflow_plan, context or {})
            
            # Update workflow status
            workflow_plan.end_time = datetime.now()
            if result.success:
                workflow_plan.status = WorkflowStatus.COMPLETED
            else:
                workflow_plan.status = WorkflowStatus.FAILED
            
            # Record execution history
            self._record_workflow_execution(workflow_plan, result)
            
            logger.info(f"Workflow execution completed: {workflow_plan.name} - Success: {result.success}")
            return result
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            workflow_plan.status = WorkflowStatus.FAILED
            workflow_plan.end_time = datetime.now()
            
            result = WorkflowResult(
                workflow_id=workflow_plan.id,
                success=False,
                error=str(e),
                steps_completed=[],
                results={},
                execution_time=0.0
            )
            
            self._record_workflow_execution(workflow_plan, result)
            return result
            
        finally:
            # Clean up active workflow tracking
            with self._execution_lock:
                self._active_workflows.pop(workflow_plan.id, None)
    
    async def _execute_workflow_steps(self, workflow_plan: WorkflowPlan, 
                                    context: Dict[str, Any]) -> WorkflowResult:
        """Execute all steps in the workflow plan."""
        
        completed_steps: Set[str] = set()
        step_results: Dict[str, Any] = {}
        execution_start = datetime.now()
        
        # Continue until all steps are complete or we hit an error
        while not workflow_plan.is_complete():
            # Get steps that can be executed now
            executable_steps = workflow_plan.get_executable_steps()
            
            if not executable_steps:
                # Check if we're stuck (no executable steps but workflow not complete)
                pending_steps = workflow_plan.get_steps_by_status(WorkflowStatus.PENDING)
                if pending_steps:
                    error_msg = f"Workflow stuck: {len(pending_steps)} pending steps with unmet dependencies"
                    logger.error(error_msg)
                    return WorkflowResult(
                        workflow_id=workflow_plan.id,
                        success=False,
                        error=error_msg,
                        steps_completed=list(completed_steps),
                        results=step_results,
                        execution_time=(datetime.now() - execution_start).total_seconds()
                    )
                break
            
            # Execute steps (parallel or sequential based on configuration)
            if self.enable_parallel_execution and len(executable_steps) > 1:
                step_execution_results = await self._execute_steps_parallel(
                    executable_steps, context, step_results
                )
            else:
                step_execution_results = await self._execute_steps_sequential(
                    executable_steps, context, step_results
                )
            
            # Process step results
            for step_id, step_result in step_execution_results.items():
                if step_result["success"]:
                    completed_steps.add(step_id)
                    step_results[step_id] = step_result["result"]
                else:
                    # Handle step failure
                    step = workflow_plan.get_step(step_id)
                    if step:
                        step.status = WorkflowStatus.FAILED
                        step.error = step_result["error"]
                        
                        # Check if this is a critical failure
                        if not self._can_continue_after_failure(workflow_plan, step):
                            return WorkflowResult(
                                workflow_id=workflow_plan.id,
                                success=False,
                                error=f"Critical step failed: {step.name} - {step_result['error']}",
                                steps_completed=list(completed_steps),
                                results=step_results,
                                execution_time=(datetime.now() - execution_start).total_seconds()
                            )
        
        # Check final workflow status
        execution_time = (datetime.now() - execution_start).total_seconds()
        
        if workflow_plan.has_failed_steps():
            failed_steps = workflow_plan.get_steps_by_status(WorkflowStatus.FAILED)
            return WorkflowResult(
                workflow_id=workflow_plan.id,
                success=False,
                error=f"Workflow completed with {len(failed_steps)} failed steps",
                steps_completed=list(completed_steps),
                results=step_results,
                execution_time=execution_time
            )
        
        return WorkflowResult(
            workflow_id=workflow_plan.id,
            success=True,
            steps_completed=list(completed_steps),
            results=step_results,
            execution_time=execution_time
        )
    
    async def _execute_steps_parallel(self, steps: List[WorkflowStep], 
                                    context: Dict[str, Any], 
                                    previous_results: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Execute multiple steps in parallel."""
        
        logger.info(f"Executing {len(steps)} steps in parallel")
        
        # Limit parallel execution
        steps_to_execute = steps[:self.max_parallel_steps]
        
        # Create tasks for parallel execution
        tasks = []
        for step in steps_to_execute:
            task = asyncio.create_task(
                self._execute_single_step(step, context, previous_results)
            )
            tasks.append((step.id, task))
        
        # Wait for all tasks to complete
        results = {}
        for step_id, task in tasks:
            try:
                result = await task
                results[step_id] = result
            except Exception as e:
                logger.error(f"Parallel step execution failed for {step_id}: {e}")
                results[step_id] = {
                    "success": False,
                    "error": str(e),
                    "result": None
                }
        
        return results
    
    async def _execute_steps_sequential(self, steps: List[WorkflowStep], 
                                      context: Dict[str, Any], 
                                      previous_results: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Execute steps sequentially."""
        
        logger.info(f"Executing {len(steps)} steps sequentially")
        
        results = {}
        for step in steps:
            try:
                result = await self._execute_single_step(step, context, previous_results)
                results[step.id] = result
                
                # Update previous results for next step
                if result["success"]:
                    previous_results[step.id] = result["result"]
                
            except Exception as e:
                logger.error(f"Sequential step execution failed for {step.id}: {e}")
                results[step.id] = {
                    "success": False,
                    "error": str(e),
                    "result": None
                }
        
        return results
    
    async def _execute_single_step(self, step: WorkflowStep, 
                                 context: Dict[str, Any], 
                                 previous_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single workflow step."""
        
        logger.debug(f"Executing step: {step.name} ({step.step_type.value})")
        
        # Update step status
        step.status = WorkflowStatus.RUNNING
        step.start_time = datetime.now()
        
        try:
            # Execute based on step type
            if step.step_type == StepType.TOOL_CALL:
                result = await self._execute_tool_step(step, context, previous_results)
            elif step.step_type == StepType.ANALYSIS:
                result = await self._execute_analysis_step(step, context, previous_results)
            elif step.step_type == StepType.DECISION:
                result = await self._execute_decision_step(step, context, previous_results)
            else:
                result = {
                    "success": False,
                    "error": f"Unsupported step type: {step.step_type}",
                    "result": None
                }
            
            # Update step with result
            step.end_time = datetime.now()
            step.execution_time = (step.end_time - step.start_time).total_seconds()
            
            if result["success"]:
                step.status = WorkflowStatus.COMPLETED
                step.result = result["result"]
            else:
                step.status = WorkflowStatus.FAILED
                step.error = result["error"]
            
            return result
            
        except asyncio.TimeoutError:
            step.status = WorkflowStatus.FAILED
            step.error = "Step execution timed out"
            step.end_time = datetime.now()
            
            return {
                "success": False,
                "error": "Step execution timed out",
                "result": None
            }
            
        except Exception as e:
            step.status = WorkflowStatus.FAILED
            step.error = str(e)
            step.end_time = datetime.now()
            
            return {
                "success": False,
                "error": str(e),
                "result": None
            }
    
    async def _execute_tool_step(self, step: WorkflowStep, 
                               context: Dict[str, Any], 
                               previous_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool call step."""
        
        if not step.tool_name:
            return {
                "success": False,
                "error": "No tool specified for tool call step",
                "result": None
            }
        
        # Prepare parameters with context substitution
        parameters = self._prepare_step_parameters(step, context, previous_results)
        
        try:
            # Execute with timeout
            timeout = step.timeout or 30
            timeout_with_buffer = timeout + self.step_timeout_buffer
            
            if asyncio.iscoroutinefunction(self.tool_executor):
                result = await asyncio.wait_for(
                    self.tool_executor(step.tool_name, parameters),
                    timeout=timeout_with_buffer
                )
            else:
                # Run sync tool executor in thread pool
                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(
                        self._thread_pool,
                        self.tool_executor,
                        step.tool_name,
                        parameters
                    ),
                    timeout=timeout_with_buffer
                )
            
            return {
                "success": True,
                "result": result,
                "error": None
            }
            
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": f"Tool execution timed out after {timeout_with_buffer}s",
                "result": None
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "result": None
            }
    
    async def _execute_analysis_step(self, step: WorkflowStep, 
                                   context: Dict[str, Any], 
                                   previous_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an analysis step using LLM."""
        
        if not self.llm:
            return {
                "success": False,
                "error": "No LLM provider available for analysis step",
                "result": None
            }
        
        try:
            # Build analysis prompt
            analysis_prompt = self._build_analysis_prompt(step, context, previous_results)
            
            # Get LLM response
            from llm.base import Message
            messages = [Message(role="user", content=analysis_prompt)]
            
            response = self.llm.generate_response(messages, temperature=0.1)
            
            # Try to parse structured result if possible
            analysis_result = self._parse_analysis_result(response.content)
            
            return {
                "success": True,
                "result": analysis_result,
                "error": None
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "result": None
            }
    
    async def _execute_decision_step(self, step: WorkflowStep, 
                                   context: Dict[str, Any], 
                                   previous_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a decision step using LLM."""
        
        if not self.llm:
            return {
                "success": False,
                "error": "No LLM provider available for decision step",
                "result": None
            }
        
        try:
            # Build decision prompt
            decision_prompt = self._build_decision_prompt(step, context, previous_results)
            
            # Get LLM response
            from llm.base import Message
            messages = [Message(role="user", content=decision_prompt)]
            
            response = self.llm.generate_response(messages, temperature=0.1)
            
            # Parse decision result
            decision_result = self._parse_decision_result(response.content)
            
            return {
                "success": True,
                "result": decision_result,
                "error": None
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "result": None
            }
    
    def _prepare_step_parameters(self, step: WorkflowStep, 
                               context: Dict[str, Any], 
                               previous_results: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare step parameters with context and result substitution."""
        
        parameters = step.parameters.copy()
        
        # Simple parameter substitution
        for key, value in parameters.items():
            if isinstance(value, str):
                # Replace context variables
                for ctx_key, ctx_value in context.items():
                    placeholder = f"{{context.{ctx_key}}}"
                    if placeholder in value:
                        parameters[key] = value.replace(placeholder, str(ctx_value))
                
                # Replace previous step results
                for step_id, result in previous_results.items():
                    placeholder = f"{{steps.{step_id}}}"
                    if placeholder in value:
                        parameters[key] = value.replace(placeholder, str(result))
        
        return parameters
    
    def _build_analysis_prompt(self, step: WorkflowStep, 
                             context: Dict[str, Any], 
                             previous_results: Dict[str, Any]) -> str:
        """Build prompt for analysis step."""
        
        context_str = json.dumps(context, indent=2) if context else "None"
        results_str = json.dumps(previous_results, indent=2) if previous_results else "None"
        
        return f"""Perform the following analysis task:

Task: {step.description}

Context: {context_str}

Previous Step Results: {results_str}

Parameters: {json.dumps(step.parameters, indent=2)}

Please provide a detailed analysis and return the results in a structured format.
If specific output format is required, follow the parameters specification.
"""
    
    def _build_decision_prompt(self, step: WorkflowStep, 
                             context: Dict[str, Any], 
                             previous_results: Dict[str, Any]) -> str:
        """Build prompt for decision step."""
        
        context_str = json.dumps(context, indent=2) if context else "None"
        results_str = json.dumps(previous_results, indent=2) if previous_results else "None"
        
        return f"""Make a decision for the following task:

Task: {step.description}

Context: {context_str}

Previous Step Results: {results_str}

Parameters: {json.dumps(step.parameters, indent=2)}

Please analyze the available information and make a clear decision.
Return your decision in JSON format with the following structure:
{{
    "decision": "your_decision",
    "reasoning": "explanation of your reasoning",
    "confidence": 0.0-1.0,
    "next_actions": ["action1", "action2"]
}}
"""
    
    def _parse_analysis_result(self, content: str) -> Dict[str, Any]:
        """Parse analysis result from LLM response."""
        try:
            # Try to extract JSON if present
            start_idx = content.find('{')
            end_idx = content.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = content[start_idx:end_idx]
                return json.loads(json_str)
            else:
                # Return as text result
                return {"analysis": content.strip()}
                
        except json.JSONDecodeError:
            return {"analysis": content.strip()}
    
    def _parse_decision_result(self, content: str) -> Dict[str, Any]:
        """Parse decision result from LLM response."""
        try:
            # Try to extract JSON
            start_idx = content.find('{')
            end_idx = content.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = content[start_idx:end_idx]
                decision_data = json.loads(json_str)
                
                # Ensure required fields
                if "decision" not in decision_data:
                    decision_data["decision"] = "unknown"
                if "reasoning" not in decision_data:
                    decision_data["reasoning"] = content.strip()
                if "confidence" not in decision_data:
                    decision_data["confidence"] = 0.5
                
                return decision_data
            else:
                # Fallback format
                return {
                    "decision": "unknown",
                    "reasoning": content.strip(),
                    "confidence": 0.5,
                    "next_actions": []
                }
                
        except json.JSONDecodeError:
            return {
                "decision": "unknown",
                "reasoning": content.strip(),
                "confidence": 0.5,
                "next_actions": []
            }
    
    def _can_continue_after_failure(self, workflow_plan: WorkflowPlan, failed_step: WorkflowStep) -> bool:
        """Determine if workflow can continue after a step failure."""
        
        # Check if any remaining steps depend on the failed step
        for step in workflow_plan.steps:
            if step.status == WorkflowStatus.PENDING:
                for dependency in step.dependencies:
                    if dependency.step_id == failed_step.id:
                        return False
        
        return True
    
    def _record_workflow_execution(self, workflow_plan: WorkflowPlan, result: WorkflowResult) -> None:
        """Record workflow execution in history."""
        
        execution_record = {
            "workflow_id": workflow_plan.id,
            "workflow_name": workflow_plan.name,
            "timestamp": datetime.now().isoformat(),
            "success": result.success,
            "execution_time": result.execution_time,
            "steps_total": len(workflow_plan.steps),
            "steps_completed": len(result.steps_completed),
            "error": result.error
        }
        
        self.execution_history.append(execution_record)
        
        # Keep only the last 100 executions
        if len(self.execution_history) > 100:
            self.execution_history = self.execution_history[-100:]
    
    def get_active_workflows(self) -> Dict[str, Dict[str, Any]]:
        """Get information about currently active workflows."""
        with self._execution_lock:
            active_info = {}
            for workflow_id, workflow in self._active_workflows.items():
                progress = workflow.get_progress()
                active_info[workflow_id] = {
                    "name": workflow.name,
                    "status": workflow.status.value,
                    "progress": progress,
                    "start_time": workflow.start_time.isoformat() if workflow.start_time else None
                }
            return active_info
    
    def get_execution_statistics(self) -> Dict[str, Any]:
        """Get execution statistics."""
        if not self.execution_history:
            return {
                "total_workflows": 0,
                "successful_workflows": 0,
                "failed_workflows": 0,
                "success_rate": 0.0,
                "average_execution_time": 0.0,
                "average_steps_per_workflow": 0.0
            }
        
        total = len(self.execution_history)
        successful = sum(1 for record in self.execution_history if record["success"])
        
        avg_execution_time = sum(record["execution_time"] for record in self.execution_history) / total
        avg_steps = sum(record["steps_total"] for record in self.execution_history) / total
        
        return {
            "total_workflows": total,
            "successful_workflows": successful,
            "failed_workflows": total - successful,
            "success_rate": successful / total,
            "average_execution_time": avg_execution_time,
            "average_steps_per_workflow": avg_steps
        }
    
    def cancel_workflow(self, workflow_id: str) -> bool:
        """Cancel an active workflow."""
        with self._execution_lock:
            if workflow_id in self._active_workflows:
                workflow = self._active_workflows[workflow_id]
                workflow.status = WorkflowStatus.CANCELLED
                
                # Cancel pending steps
                for step in workflow.steps:
                    if step.status == WorkflowStatus.PENDING:
                        step.status = WorkflowStatus.CANCELLED
                
                logger.info(f"Cancelled workflow: {workflow.name}")
                return True
            return False
    
    def set_execution_config(self, **config) -> None:
        """Update execution configuration."""
        
        if "max_parallel_steps" in config:
            self.max_parallel_steps = max(1, min(config["max_parallel_steps"], 20))
        
        if "step_timeout_buffer" in config:
            self.step_timeout_buffer = max(0, config["step_timeout_buffer"])
        
        if "enable_parallel_execution" in config:
            self.enable_parallel_execution = bool(config["enable_parallel_execution"])
        
        if "enable_step_retry" in config:
            self.enable_step_retry = bool(config["enable_step_retry"])
        
        logger.info(f"Updated execution configuration: {config}")
    
    def get_execution_history(self) -> List[Dict[str, Any]]:
        """Get workflow execution history."""
        return self.execution_history.copy()
    
    def clear_execution_history(self) -> None:
        """Clear execution history."""
        self.execution_history.clear()
    
    def shutdown(self) -> None:
        """Shutdown the executor and clean up resources."""
        # Cancel all active workflows
        with self._execution_lock:
            for workflow_id in list(self._active_workflows.keys()):
                self.cancel_workflow(workflow_id)
        
        # Shutdown thread pool
        self._thread_pool.shutdown(wait=True)
        
        logger.info("Workflow executor shutdown complete")


