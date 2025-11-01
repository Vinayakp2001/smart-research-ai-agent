"""Workflow orchestration module for multi-step task execution."""

# Always import models first as they have no dependencies
from .models import WorkflowStep, WorkflowPlan, WorkflowStatus, StepDependency, WorkflowResult

# Define what's available by default
__all__ = [
    "WorkflowStep",
    "WorkflowPlan", 
    "WorkflowStatus",
    "StepDependency",
    "WorkflowResult"
]

# Import planner and executor with error handling - only when explicitly requested
def _import_planner():
    """Lazy import of WorkflowPlanner."""
    try:
        from .planner import WorkflowPlanner
        return WorkflowPlanner
    except ImportError as e:
        print(f"Warning: WorkflowPlanner not available: {e}")
        return None

def _import_executor():
    """Lazy import of WorkflowExecutor."""
    try:
        from .executor import WorkflowExecutor
        return WorkflowExecutor
    except ImportError as e:
        print(f"Warning: WorkflowExecutor not available: {e}")
        return None

# Make classes available through lazy loading
def __getattr__(name):
    if name == "WorkflowPlanner":
        planner = _import_planner()
        if planner:
            globals()[name] = planner
            __all__.append(name)
            return planner
        raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
    elif name == "WorkflowExecutor":
        executor = _import_executor()
        if executor:
            globals()[name] = executor
            __all__.append(name)
            return executor
        raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")