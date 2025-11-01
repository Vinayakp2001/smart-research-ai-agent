"""Workflow planning engine using LLM for task decomposition."""

import json
import logging
from typing import Dict, List, Any, Optional, Set, Tuple
from datetime import datetime
import uuid

import sys
import os
# Add src to path for absolute imports
if 'src' not in sys.path:
    src_path = os.path.join(os.path.dirname(os.path.dirname(__file__)))
    sys.path.insert(0, src_path)

from workflow.models import WorkflowPlan, WorkflowStep, StepType, StepDependency, WorkflowStatus
from llm.base import BaseLLM, Message

logger = logging.getLogger(__name__)


class WorkflowPlanner:
    """LLM-powered workflow planner for multi-step task decomposition."""
    
    def __init__(self, llm_provider: BaseLLM, available_tools: List[Dict[str, Any]] = None):
        self.llm = llm_provider
        self.available_tools = available_tools or []
        self.planning_history: List[Dict[str, Any]] = []
        
        # Planning configuration
        self.max_steps = 20
        self.max_planning_iterations = 3
        self.enable_parallel_execution = True
        self.enable_optimization = True
        
        # Tool categorization for better planning
        self._tool_categories = self._categorize_tools()
    
    def create_workflow_plan(self, query: str, context: Optional[Dict[str, Any]] = None) -> WorkflowPlan:
        """
        Create a workflow plan for the given query.
        
        Args:
            query: The user's request/task description
            context: Additional context for planning
            
        Returns:
            WorkflowPlan: A structured workflow plan
        """
        logger.info(f"Creating workflow plan for query: {query[:100]}...")
        
        try:
            # Step 1: Analyze the query and determine complexity
            analysis = self._analyze_query(query, context)
            
            # Step 2: Generate initial workflow steps
            initial_steps = self._generate_initial_steps(query, analysis, context)
            
            # Step 3: Analyze tool dependencies
            steps_with_deps = self._analyze_dependencies(initial_steps)
            
            # Step 4: Optimize workflow if enabled
            if self.enable_optimization:
                optimized_steps = self._optimize_workflow(steps_with_deps, analysis)
            else:
                optimized_steps = steps_with_deps
            
            # Step 5: Create and validate the workflow plan
            workflow_plan = self._create_plan(query, optimized_steps, analysis)
            
            # Step 6: Validate the plan
            validation_issues = workflow_plan.validate()
            if validation_issues:
                logger.warning(f"Workflow validation issues: {validation_issues}")
                # Attempt to fix common issues
                workflow_plan = self._fix_validation_issues(workflow_plan, validation_issues)
            
            # Store planning history
            self._record_planning_session(query, workflow_plan, analysis)
            
            logger.info(f"Created workflow plan with {len(workflow_plan.steps)} steps")
            return workflow_plan
            
        except Exception as e:
            logger.error(f"Error creating workflow plan: {e}")
            # Return a simple fallback plan
            return self._create_fallback_plan(query)
    
    def _analyze_query(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Analyze the query to understand complexity and requirements."""
        
        analysis_prompt = self._build_analysis_prompt(query, context)
        
        try:
            messages = [Message(role="user", content=analysis_prompt)]
            response = self.llm.generate_response(messages, temperature=0.1)
            
            # Parse the LLM response to extract analysis
            analysis = self._parse_analysis_response(response.content)
            
            # Add some heuristic analysis as fallback
            analysis.update(self._heuristic_analysis(query))
            
            return analysis
            
        except Exception as e:
            logger.warning(f"LLM analysis failed, using heuristic analysis: {e}")
            return self._heuristic_analysis(query)
    
    def _build_analysis_prompt(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Build the prompt for query analysis."""
        
        available_tools_str = self._format_available_tools()
        context_str = json.dumps(context, indent=2) if context else "None"
        
        return f"""Analyze the following user query to determine the workflow requirements:

Query: "{query}"

Context: {context_str}

Available Tools:
{available_tools_str}

Please analyze this query and provide a JSON response with the following structure:
{{
    "complexity": "simple|moderate|complex",
    "estimated_steps": <number>,
    "required_capabilities": ["search", "analysis", "automation", "etc"],
    "parallel_opportunities": ["step1", "step2"],
    "key_entities": ["entity1", "entity2"],
    "success_criteria": "description of what success looks like",
    "potential_challenges": ["challenge1", "challenge2"],
    "recommended_approach": "description of recommended approach"
}}

Focus on identifying:
1. What tools will be needed
2. What steps can run in parallel
3. What dependencies exist between steps
4. What could go wrong and how to handle it
"""
    
    def _format_available_tools(self) -> str:
        """Format available tools for the prompt."""
        if not self.available_tools:
            return "No tools available"
        
        tool_descriptions = []
        for tool in self.available_tools:
            if isinstance(tool, dict) and "function" in tool:
                func_info = tool["function"]
                name = func_info.get("name", "unknown")
                desc = func_info.get("description", "No description")
                tool_descriptions.append(f"- {name}: {desc}")
            else:
                tool_descriptions.append(f"- {str(tool)}")
        
        return "\n".join(tool_descriptions)
    
    def _parse_analysis_response(self, response_content: str) -> Dict[str, Any]:
        """Parse the LLM analysis response."""
        try:
            # Try to extract JSON from the response
            start_idx = response_content.find('{')
            end_idx = response_content.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_content[start_idx:end_idx]
                return json.loads(json_str)
            else:
                logger.warning("No JSON found in analysis response")
                return {}
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse analysis JSON: {e}")
            return {}
    
    def _heuristic_analysis(self, query: str) -> Dict[str, Any]:
        """Perform heuristic analysis as fallback."""
        query_lower = query.lower()
        
        # Estimate complexity based on keywords
        complexity_indicators = {
            "simple": ["what", "who", "when", "where", "define"],
            "moderate": ["how", "analyze", "compare", "find", "search"],
            "complex": ["research", "comprehensive", "detailed", "multiple", "workflow"]
        }
        
        complexity = "simple"
        for level, keywords in complexity_indicators.items():
            if any(keyword in query_lower for keyword in keywords):
                complexity = level
        
        # Identify required capabilities
        capabilities = []
        if any(word in query_lower for word in ["search", "find", "lookup", "information"]):
            capabilities.append("search")
        if any(word in query_lower for word in ["analyze", "calculate", "process", "code"]):
            capabilities.append("analysis")
        if any(word in query_lower for word in ["website", "page", "navigate", "browser"]):
            capabilities.append("automation")
        
        # Estimate steps based on complexity and capabilities
        estimated_steps = len(capabilities) + (2 if complexity == "complex" else 1)
        
        return {
            "complexity": complexity,
            "estimated_steps": min(estimated_steps, self.max_steps),
            "required_capabilities": capabilities,
            "parallel_opportunities": [],
            "key_entities": [],
            "success_criteria": "Complete the requested task successfully",
            "potential_challenges": ["Tool availability", "Data quality"],
            "recommended_approach": "Sequential execution with error handling"
        }
    
    def _generate_initial_steps(self, query: str, analysis: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Generate initial workflow steps using LLM."""
        
        planning_prompt = self._build_planning_prompt(query, analysis, context)
        
        try:
            messages = [Message(role="user", content=planning_prompt)]
            response = self.llm.generate_response(messages, temperature=0.2)
            
            # Parse the workflow steps from response
            steps = self._parse_workflow_steps(response.content)
            
            if not steps:
                logger.warning("No steps parsed from LLM response, using fallback")
                steps = self._generate_fallback_steps(query, analysis)
            
            return steps
            
        except Exception as e:
            logger.warning(f"LLM planning failed, using fallback steps: {e}")
            return self._generate_fallback_steps(query, analysis)
    
    def _build_planning_prompt(self, query: str, analysis: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> str:
        """Build the prompt for workflow planning."""
        
        available_tools_str = self._format_available_tools()
        analysis_str = json.dumps(analysis, indent=2)
        context_str = json.dumps(context, indent=2) if context else "None"
        
        return f"""Create a detailed workflow plan for the following query:

Query: "{query}"

Analysis: {analysis_str}

Context: {context_str}

Available Tools:
{available_tools_str}

Please create a workflow plan as a JSON array of steps. Each step should have:
{{
    "id": "unique_step_id",
    "name": "Step Name",
    "description": "Detailed description of what this step does",
    "step_type": "tool_call|analysis|decision",
    "tool_name": "name_of_tool_to_use",
    "parameters": {{"param1": "value1"}},
    "priority": 1-10,
    "timeout": 30,
    "max_retries": 2
}}

Guidelines:
1. Break down the task into logical, manageable steps
2. Use available tools appropriately
3. Consider error handling and retries
4. Optimize for efficiency and reliability
5. Limit to {self.max_steps} steps maximum
6. Make steps as independent as possible for parallel execution

Return only the JSON array of steps, no additional text.
"""
    
    def _parse_workflow_steps(self, response_content: str) -> List[Dict[str, Any]]:
        """Parse workflow steps from LLM response."""
        try:
            # Try to extract JSON array from the response
            start_idx = response_content.find('[')
            end_idx = response_content.rfind(']') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_content[start_idx:end_idx]
                steps_data = json.loads(json_str)
                
                if isinstance(steps_data, list):
                    return steps_data
            
            logger.warning("No valid JSON array found in workflow response")
            return []
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse workflow JSON: {e}")
            return []
    
    def _generate_fallback_steps(self, query: str, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate fallback steps when LLM planning fails."""
        steps = []
        
        # Create a simple step based on required capabilities
        capabilities = analysis.get("required_capabilities", [])
        
        if "search" in capabilities:
            steps.append({
                "id": "search_step",
                "name": "Search for Information",
                "description": f"Search for information related to: {query}",
                "step_type": "tool_call",
                "tool_name": "search_web",
                "parameters": {"query": query},
                "priority": 5,
                "timeout": 30,
                "max_retries": 2
            })
        
        if "analysis" in capabilities:
            steps.append({
                "id": "analysis_step",
                "name": "Analyze Results",
                "description": "Analyze the gathered information",
                "step_type": "analysis",
                "tool_name": "python_executor",
                "parameters": {"code": f"# Analyze results for: {query}"},
                "priority": 4,
                "timeout": 60,
                "max_retries": 1
            })
        
        # If no specific capabilities, create a general step
        if not steps:
            steps.append({
                "id": "general_step",
                "name": "Process Request",
                "description": f"Process the request: {query}",
                "step_type": "analysis",
                "tool_name": None,
                "parameters": {},
                "priority": 5,
                "timeout": 30,
                "max_retries": 1
            })
        
        return steps
    
    def _analyze_dependencies(self, steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze and add dependencies between workflow steps."""
        
        # Create a mapping of step IDs for reference
        step_ids = [step.get("id", f"step_{i}") for i, step in enumerate(steps)]
        
        # Analyze dependencies using heuristics and LLM if available
        for i, step in enumerate(steps):
            dependencies = []
            
            # Heuristic dependency analysis
            step_type = step.get("step_type", "")
            tool_name = step.get("tool_name", "")
            
            # Analysis steps typically depend on data gathering steps
            if step_type == "analysis" and i > 0:
                # Find the most recent data gathering step
                for j in range(i - 1, -1, -1):
                    prev_step = steps[j]
                    prev_tool = prev_step.get("tool_name", "")
                    if prev_tool in ["search_web", "navigate_to_page", "extract_data"]:
                        dependencies.append({
                            "step_id": step_ids[j],
                            "dependency_type": "completion"
                        })
                        break
            
            # Decision steps depend on analysis steps
            if step_type == "decision" and i > 0:
                for j in range(i - 1, -1, -1):
                    prev_step = steps[j]
                    if prev_step.get("step_type") == "analysis":
                        dependencies.append({
                            "step_id": step_ids[j],
                            "dependency_type": "completion"
                        })
                        break
            
            # Add dependencies to step
            step["dependencies"] = dependencies
        
        return steps
    
    def _optimize_workflow(self, steps: List[Dict[str, Any]], analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Optimize the workflow for better performance."""
        
        if not self.enable_parallel_execution:
            return steps
        
        # Identify steps that can run in parallel
        parallel_groups = self._identify_parallel_groups(steps)
        
        # Optimize step ordering for better resource utilization
        optimized_steps = self._optimize_step_ordering(steps, parallel_groups)
        
        # Add timeout optimizations
        optimized_steps = self._optimize_timeouts(optimized_steps, analysis)
        
        return optimized_steps
    
    def _identify_parallel_groups(self, steps: List[Dict[str, Any]]) -> List[List[str]]:
        """Identify groups of steps that can run in parallel."""
        parallel_groups = []
        
        # Simple heuristic: steps with no dependencies can run in parallel
        independent_steps = []
        for step in steps:
            dependencies = step.get("dependencies", [])
            if not dependencies:
                independent_steps.append(step.get("id"))
        
        if len(independent_steps) > 1:
            parallel_groups.append(independent_steps)
        
        return parallel_groups
    
    def _optimize_step_ordering(self, steps: List[Dict[str, Any]], parallel_groups: List[List[str]]) -> List[Dict[str, Any]]:
        """Optimize the ordering of steps for better execution."""
        
        # Sort steps by priority (higher priority first)
        steps_with_priority = []
        for step in steps:
            priority = step.get("priority", 5)
            steps_with_priority.append((priority, step))
        
        steps_with_priority.sort(key=lambda x: x[0], reverse=True)
        
        return [step for _, step in steps_with_priority]
    
    def _optimize_timeouts(self, steps: List[Dict[str, Any]], analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Optimize timeouts based on step complexity."""
        
        complexity = analysis.get("complexity", "simple")
        
        # Adjust timeouts based on complexity
        timeout_multiplier = {
            "simple": 1.0,
            "moderate": 1.5,
            "complex": 2.0
        }.get(complexity, 1.0)
        
        for step in steps:
            current_timeout = step.get("timeout", 30)
            step["timeout"] = int(current_timeout * timeout_multiplier)
        
        return steps
    
    def _create_plan(self, query: str, steps: List[Dict[str, Any]], analysis: Dict[str, Any]) -> WorkflowPlan:
        """Create a WorkflowPlan object from the planned steps."""
        
        plan_id = str(uuid.uuid4())
        plan_name = f"Workflow for: {query[:50]}..."
        plan_description = analysis.get("success_criteria", "Execute the requested workflow")
        
        # Convert step dictionaries to WorkflowStep objects
        workflow_steps = []
        for step_data in steps:
            # Create dependencies
            dependencies = []
            for dep_data in step_data.get("dependencies", []):
                dependencies.append(StepDependency(
                    step_id=dep_data.get("step_id"),
                    dependency_type=dep_data.get("dependency_type", "completion"),
                    condition=dep_data.get("condition")
                ))
            
            # Determine step type
            step_type_str = step_data.get("step_type", "tool_call")
            step_type = StepType.TOOL_CALL
            if step_type_str == "analysis":
                step_type = StepType.ANALYSIS
            elif step_type_str == "decision":
                step_type = StepType.DECISION
            
            # Create WorkflowStep
            workflow_step = WorkflowStep(
                id=step_data.get("id", str(uuid.uuid4())),
                name=step_data.get("name", "Unnamed Step"),
                description=step_data.get("description", ""),
                step_type=step_type,
                tool_name=step_data.get("tool_name"),
                parameters=step_data.get("parameters", {}),
                dependencies=dependencies,
                priority=step_data.get("priority", 5),
                timeout=step_data.get("timeout", 30),
                max_retries=step_data.get("max_retries", 1)
            )
            
            workflow_steps.append(workflow_step)
        
        # Create the workflow plan
        workflow_plan = WorkflowPlan(
            id=plan_id,
            name=plan_name,
            description=plan_description,
            steps=workflow_steps
        )
        
        # Add metadata from analysis
        workflow_plan.metadata = {
            "complexity": analysis.get("complexity", "unknown"),
            "estimated_steps": analysis.get("estimated_steps", len(workflow_steps)),
            "required_capabilities": analysis.get("required_capabilities", []),
            "planning_timestamp": datetime.now().isoformat()
        }
        
        return workflow_plan
    
    def _fix_validation_issues(self, workflow_plan: WorkflowPlan, issues: List[str]) -> WorkflowPlan:
        """Attempt to fix common validation issues."""
        
        # Fix duplicate step IDs
        if "Duplicate step IDs found" in issues:
            seen_ids = set()
            for step in workflow_plan.steps:
                if step.id in seen_ids:
                    step.id = str(uuid.uuid4())
                seen_ids.add(step.id)
        
        # Fix invalid dependencies by removing them
        if any("invalid dependency" in issue for issue in issues):
            valid_step_ids = {step.id for step in workflow_plan.steps}
            for step in workflow_plan.steps:
                step.dependencies = [
                    dep for dep in step.dependencies 
                    if dep.step_id in valid_step_ids
                ]
        
        return workflow_plan
    
    def _create_fallback_plan(self, query: str) -> WorkflowPlan:
        """Create a simple fallback plan when planning fails."""
        
        plan_id = str(uuid.uuid4())
        fallback_step = WorkflowStep(
            id=str(uuid.uuid4()),
            name="Process Request",
            description=f"Process the request: {query}",
            step_type=StepType.ANALYSIS,
            parameters={"query": query}
        )
        
        return WorkflowPlan(
            id=plan_id,
            name=f"Fallback Plan: {query[:30]}...",
            description="Simple fallback workflow plan",
            steps=[fallback_step]
        )
    
    def _record_planning_session(self, query: str, workflow_plan: WorkflowPlan, analysis: Dict[str, Any]) -> None:
        """Record the planning session for future reference."""
        
        session_record = {
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "workflow_id": workflow_plan.id,
            "step_count": len(workflow_plan.steps),
            "analysis": analysis,
            "validation_issues": workflow_plan.validate()
        }
        
        self.planning_history.append(session_record)
        
        # Keep only the last 100 planning sessions
        if len(self.planning_history) > 100:
            self.planning_history = self.planning_history[-100:]
    
    def _categorize_tools(self) -> Dict[str, List[str]]:
        """Categorize available tools for better planning."""
        
        categories = {
            "search": [],
            "analysis": [],
            "automation": [],
            "utility": [],
            "other": []
        }
        
        for tool in self.available_tools:
            if isinstance(tool, dict) and "function" in tool:
                func_info = tool["function"]
                tool_name = func_info.get("name", "")
                description = func_info.get("description", "").lower()
                
                # Categorize based on name and description
                if any(keyword in tool_name.lower() or keyword in description 
                       for keyword in ["search", "find", "lookup", "query"]):
                    categories["search"].append(tool_name)
                elif any(keyword in tool_name.lower() or keyword in description 
                         for keyword in ["analyze", "calculate", "process", "execute", "python"]):
                    categories["analysis"].append(tool_name)
                elif any(keyword in tool_name.lower() or keyword in description 
                         for keyword in ["navigate", "click", "fill", "browser", "page"]):
                    categories["automation"].append(tool_name)
                elif any(keyword in tool_name.lower() or keyword in description 
                         for keyword in ["file", "directory", "read", "write", "list"]):
                    categories["utility"].append(tool_name)
                else:
                    categories["other"].append(tool_name)
        
        return categories
    
    def get_planning_statistics(self) -> Dict[str, Any]:
        """Get statistics about planning sessions."""
        
        if not self.planning_history:
            return {"total_sessions": 0}
        
        total_sessions = len(self.planning_history)
        avg_steps = sum(session["step_count"] for session in self.planning_history) / total_sessions
        
        complexity_counts = {}
        for session in self.planning_history:
            complexity = session.get("analysis", {}).get("complexity", "unknown")
            complexity_counts[complexity] = complexity_counts.get(complexity, 0) + 1
        
        return {
            "total_sessions": total_sessions,
            "average_steps_per_workflow": avg_steps,
            "complexity_distribution": complexity_counts,
            "available_tools": len(self.available_tools),
            "tool_categories": {cat: len(tools) for cat, tools in self._tool_categories.items()}
        }
    
    def update_available_tools(self, tools: List[Dict[str, Any]]) -> None:
        """Update the list of available tools."""
        self.available_tools = tools
        self._tool_categories = self._categorize_tools()
        logger.info(f"Updated available tools: {len(tools)} tools")
    
    def set_planning_config(self, **config) -> None:
        """Update planning configuration."""
        
        if "max_steps" in config:
            self.max_steps = max(1, min(config["max_steps"], 50))
        
        if "max_planning_iterations" in config:
            self.max_planning_iterations = max(1, min(config["max_planning_iterations"], 10))
        
        if "enable_parallel_execution" in config:
            self.enable_parallel_execution = bool(config["enable_parallel_execution"])
        
        if "enable_optimization" in config:
            self.enable_optimization = bool(config["enable_optimization"])
        
        logger.info(f"Updated planning configuration: {config}")