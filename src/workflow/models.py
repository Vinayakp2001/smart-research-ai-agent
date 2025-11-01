"""Data models for workflow orchestration."""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Set
from enum import Enum
from datetime import datetime
import uuid


class WorkflowStatus(Enum):
    """Status of a workflow or workflow step."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class StepType(Enum):
    """Type of workflow step."""
    TOOL_CALL = "tool_call"
    ANALYSIS = "analysis"
    DECISION = "decision"
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"
    CONDITIONAL = "conditional"


@dataclass
class StepDependency:
    """Represents a dependency between workflow steps."""
    step_id: str
    dependency_type: str = "completion"  # completion, output, condition
    condition: Optional[str] = None  # For conditional dependencies
    
    def __post_init__(self):
        if self.dependency_type == "condition" and not self.condition:
            raise ValueError("Condition must be specified for conditional dependencies")


@dataclass
class WorkflowStep:
    """Represents a single step in a workflow."""
    id: str
    name: str
    description: str
    step_type: StepType
    tool_name: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[StepDependency] = field(default_factory=list)
    
    # Execution state
    status: WorkflowStatus = WorkflowStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    execution_time: float = 0.0
    
    # Metadata
    priority: int = 0  # Higher numbers = higher priority
    timeout: Optional[int] = None  # Timeout in seconds
    retry_count: int = 0
    max_retries: int = 0
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
    
    def can_execute(self, completed_steps: Set[str]) -> bool:
        """Check if this step can be executed based on dependencies."""
        if self.status != WorkflowStatus.PENDING:
            return False
        
        for dependency in self.dependencies:
            if dependency.step_id not in completed_steps:
                return False
        
        return True
    
    def is_terminal(self) -> bool:
        """Check if this step is in a terminal state."""
        return self.status in [
            WorkflowStatus.COMPLETED,
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
            WorkflowStatus.SKIPPED
        ]
    
    def get_execution_duration(self) -> float:
        """Get execution duration in seconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return self.execution_time
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert step to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "step_type": self.step_type.value,
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "dependencies": [
                {
                    "step_id": dep.step_id,
                    "dependency_type": dep.dependency_type,
                    "condition": dep.condition
                }
                for dep in self.dependencies
            ],
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "execution_time": self.execution_time,
            "priority": self.priority,
            "timeout": self.timeout,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries
        }


@dataclass
class WorkflowPlan:
    """Represents a complete workflow plan with multiple steps."""
    id: str
    name: str
    description: str
    steps: List[WorkflowStep] = field(default_factory=list)
    
    # Execution state
    status: WorkflowStatus = WorkflowStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    created_by: str = "system"
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
    
    def add_step(self, step: WorkflowStep) -> None:
        """Add a step to the workflow."""
        self.steps.append(step)
    
    def get_step(self, step_id: str) -> Optional[WorkflowStep]:
        """Get a step by ID."""
        for step in self.steps:
            if step.id == step_id:
                return step
        return None
    
    def get_executable_steps(self) -> List[WorkflowStep]:
        """Get steps that can be executed now."""
        completed_step_ids = {
            step.id for step in self.steps 
            if step.status == WorkflowStatus.COMPLETED
        }
        
        executable = []
        for step in self.steps:
            if step.can_execute(completed_step_ids):
                executable.append(step)
        
        # Sort by priority (higher priority first)
        executable.sort(key=lambda s: s.priority, reverse=True)
        return executable
    
    def get_steps_by_status(self, status: WorkflowStatus) -> List[WorkflowStep]:
        """Get all steps with a specific status."""
        return [step for step in self.steps if step.status == status]
    
    def is_complete(self) -> bool:
        """Check if the workflow is complete."""
        if not self.steps:
            return True
        
        return all(step.is_terminal() for step in self.steps)
    
    def has_failed_steps(self) -> bool:
        """Check if any steps have failed."""
        return any(step.status == WorkflowStatus.FAILED for step in self.steps)
    
    def get_progress(self) -> Dict[str, Any]:
        """Get workflow progress information."""
        total_steps = len(self.steps)
        if total_steps == 0:
            return {"progress": 1.0, "completed": 0, "total": 0, "failed": 0}
        
        completed = len(self.get_steps_by_status(WorkflowStatus.COMPLETED))
        failed = len(self.get_steps_by_status(WorkflowStatus.FAILED))
        running = len(self.get_steps_by_status(WorkflowStatus.RUNNING))
        
        progress = completed / total_steps
        
        return {
            "progress": progress,
            "completed": completed,
            "total": total_steps,
            "failed": failed,
            "running": running,
            "pending": total_steps - completed - failed - running
        }
    
    def validate(self) -> List[str]:
        """Validate the workflow plan and return any issues."""
        issues = []
        
        # Check for duplicate step IDs
        step_ids = [step.id for step in self.steps]
        if len(step_ids) != len(set(step_ids)):
            issues.append("Duplicate step IDs found")
        
        # Check for circular dependencies
        if self._has_circular_dependencies():
            issues.append("Circular dependencies detected")
        
        # Check for invalid dependencies
        valid_step_ids = set(step_ids)
        for step in self.steps:
            for dependency in step.dependencies:
                if dependency.step_id not in valid_step_ids:
                    issues.append(f"Step {step.id} has invalid dependency: {dependency.step_id}")
        
        # Check for unreachable steps
        unreachable = self._find_unreachable_steps()
        if unreachable:
            issues.append(f"Unreachable steps found: {', '.join(unreachable)}")
        
        return issues
    
    def _has_circular_dependencies(self) -> bool:
        """Check for circular dependencies using DFS."""
        def has_cycle(step_id: str, visited: Set[str], rec_stack: Set[str]) -> bool:
            visited.add(step_id)
            rec_stack.add(step_id)
            
            step = self.get_step(step_id)
            if step:
                for dependency in step.dependencies:
                    dep_id = dependency.step_id
                    if dep_id not in visited:
                        if has_cycle(dep_id, visited, rec_stack):
                            return True
                    elif dep_id in rec_stack:
                        return True
            
            rec_stack.remove(step_id)
            return False
        
        visited = set()
        for step in self.steps:
            if step.id not in visited:
                if has_cycle(step.id, visited, set()):
                    return True
        
        return False
    
    def _find_unreachable_steps(self) -> List[str]:
        """Find steps that cannot be reached due to dependency issues."""
        # For now, just check if any step has dependencies that don't exist
        # A more sophisticated implementation would check reachability from root nodes
        unreachable = []
        step_ids = {step.id for step in self.steps}
        
        for step in self.steps:
            for dependency in step.dependencies:
                if dependency.step_id not in step_ids:
                    unreachable.append(step.id)
                    break
        
        return unreachable
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get a summary of workflow execution."""
        progress = self.get_progress()
        
        total_execution_time = 0.0
        for step in self.steps:
            if step.status == WorkflowStatus.COMPLETED:
                total_execution_time += step.get_execution_duration()
        
        return {
            "workflow_id": self.id,
            "name": self.name,
            "status": self.status.value,
            "progress": progress,
            "total_execution_time": total_execution_time,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "step_count": len(self.steps),
            "validation_issues": self.validate()
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert workflow to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "steps": [step.to_dict() for step in self.steps],
            "status": self.status.value,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
            "tags": self.tags,
            "metadata": self.metadata
        }

@dataclass
class WorkflowResult:
    """Result of workflow execution."""
    workflow_id: str
    success: bool
    steps_completed: List[str]
    results: Dict[str, Any]
    execution_time: float
    error: Optional[str] = None
    
    def get_step_result(self, step_id: str) -> Any:
        """Get result of a specific step."""
        return self.results.get(step_id)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "workflow_id": self.workflow_id,
            "success": self.success,
            "steps_completed": self.steps_completed,
            "results": self.results,
            "execution_time": self.execution_time,
            "error": self.error
        }