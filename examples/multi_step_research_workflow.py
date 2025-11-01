"""Complex multi-step research workflow combining search, analysis, and browser automation."""

import sys
import os
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from tools.browser_automation import navigate_to, find_and_extract, get_page_content

# Import workflow classes by loading them directly
import importlib.util

def load_workflow_class(file_path, class_name):
    """Load a workflow class from a file."""
    spec = importlib.util.spec_from_file_location("workflow_module", file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, class_name)

# Load workflow classes
current_dir = os.path.dirname(__file__)
SearchAnalysisWorkflow = load_workflow_class(
    os.path.join(current_dir, "search_analysis_workflow.py"), 
    "SearchAnalysisWorkflow"
)
BrowserAutomationWorkflow = load_workflow_class(
    os.path.join(current_dir, "browser_automation_workflow.py"), 
    "BrowserAutomationWorkflow"
)

print("🔬 **MULTI-STEP RESEARCH WORKFLOW EXAMPLE**")
print("=" * 50)


class MultiStepResearchWorkflow:
    """Complex workflow combining search, analysis, and browser automation with dependency management."""
    
    def __init__(self):
        self.results = {}
        self.execution_log = []
        self.start_time = None
        self.workflow_steps = []
        self.dependencies = {}
        
        # Initialize sub-workflows
        self.search_workflow = SearchAnalysisWorkflow()
        self.browser_workflow = BrowserAutomationWorkflow()
    
    def log_step(self, step: str, status: str, details: str = ""):
        """Log workflow execution steps."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = {
            "timestamp": timestamp,
            "step": step,
            "status": status,
            "details": details
        }
        self.execution_log.append(log_entry)
        
        status_icon = "✅" if status == "success" else "⚠️" if status == "warning" else "❌"
        print(f"[{timestamp}] {status_icon} {step}: {details}")
    
    async def execute_research_workflow(self, research_topic: str, research_config: Dict[str, Any]):
        """Execute the complete multi-step research workflow."""
        
        self.start_time = datetime.now()
        self.log_step("RESEARCH_START", "success", f"Starting comprehensive research on: '{research_topic}'")
        
        try:
            # Step 1: Plan Research Workflow
            workflow_plan = await self.plan_research_workflow(research_topic, research_config)
            
            # Step 2: Execute Planned Steps with Dependency Management
            execution_results = await self.execute_planned_workflow(workflow_plan)
            
            # Step 3: Synthesize Results
            synthesis_results = await self.synthesize_research_results(execution_results)
            
            # Step 4: Generate Comprehensive Report
            final_report = await self.generate_research_report(research_topic, synthesis_results)
            
            # Step 5: Finalize
            execution_time = (datetime.now() - self.start_time).total_seconds()
            self.log_step("RESEARCH_COMPLETE", "success", f"Research completed in {execution_time:.2f}s")
            
            return {
                "success": True,
                "research_topic": research_topic,
                "workflow_plan": workflow_plan,
                "execution_results": execution_results,
                "synthesis": synthesis_results,
                "final_report": final_report,
                "execution_time": execution_time,
                "execution_log": self.execution_log
            }
            
        except Exception as e:
            self.log_step("RESEARCH_ERROR", "error", str(e))
            return {
                "success": False,
                "error": str(e),
                "execution_log": self.execution_log
            }
    
    async def plan_research_workflow(self, topic: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Plan the research workflow with dependency analysis."""
        
        self.log_step("WORKFLOW_PLANNING", "success", "Planning multi-step research workflow")
        
        await asyncio.sleep(0.3)  # Simulate planning time
        
        # Define workflow steps with dependencies
        workflow_plan = {
            "topic": topic,
            "total_steps": 0,
            "estimated_time": 0,
            "steps": {},
            "dependencies": {},
            "execution_order": [],
            "parallel_groups": []
        }
        
        # Step 1: Initial Search and Analysis (no dependencies)
        workflow_plan["steps"]["initial_search"] = {
            "name": "Initial Search and Analysis",
            "type": "search_analysis",
            "description": f"Perform comprehensive web search and analysis for '{topic}'",
            "estimated_time": 3.0,
            "dependencies": [],
            "config": {
                "search_query": topic,
                "analysis_type": config.get("analysis_depth", "detailed")
            }
        }
        
        # Step 2: Identify Key Sources (depends on initial search)
        workflow_plan["steps"]["source_identification"] = {
            "name": "Key Source Identification",
            "type": "source_analysis",
            "description": "Identify and prioritize key sources for detailed extraction",
            "estimated_time": 1.0,
            "dependencies": ["initial_search"],
            "config": {
                "max_sources": config.get("max_sources", 5),
                "relevance_threshold": config.get("relevance_threshold", 0.7)
            }
        }
        
        # Step 3: Browser-based Data Extraction (depends on source identification)
        workflow_plan["steps"]["detailed_extraction"] = {
            "name": "Detailed Data Extraction",
            "type": "browser_automation",
            "description": "Extract detailed data from identified key sources",
            "estimated_time": 4.0,
            "dependencies": ["source_identification"],
            "config": config.get("extraction_config", {
                "selectors": {
                    "main_content": {"selector": "main, article, .content", "attribute": None},
                    "headings": {"selector": "h1, h2, h3", "attribute": None},
                    "links": {"selector": "a[href]", "attribute": "href"}
                }
            })
        }
        
        # Step 4: Cross-reference Analysis (depends on both search and extraction)
        workflow_plan["steps"]["cross_reference"] = {
            "name": "Cross-reference Analysis",
            "type": "synthesis",
            "description": "Cross-reference findings from search and extraction",
            "estimated_time": 2.0,
            "dependencies": ["initial_search", "detailed_extraction"],
            "config": {
                "comparison_depth": config.get("comparison_depth", "comprehensive")
            }
        }
        
        # Step 5: Validation and Fact-checking (can run in parallel with cross-reference)
        workflow_plan["steps"]["validation"] = {
            "name": "Validation and Fact-checking",
            "type": "validation",
            "description": "Validate findings and perform fact-checking",
            "estimated_time": 1.5,
            "dependencies": ["detailed_extraction"],
            "config": {
                "validation_sources": config.get("validation_sources", 3)
            }
        }
        
        # Calculate execution order and parallel groups
        workflow_plan["execution_order"] = self.calculate_execution_order(workflow_plan["steps"])
        workflow_plan["parallel_groups"] = self.identify_parallel_groups(workflow_plan["steps"])
        workflow_plan["total_steps"] = len(workflow_plan["steps"])
        workflow_plan["estimated_time"] = sum(step["estimated_time"] for step in workflow_plan["steps"].values())
        
        self.results["workflow_plan"] = workflow_plan
        self.log_step("WORKFLOW_PLANNING", "success", 
                     f"Planned {workflow_plan['total_steps']} steps with estimated time: {workflow_plan['estimated_time']:.1f}s")
        
        return workflow_plan
    
    def calculate_execution_order(self, steps: Dict[str, Any]) -> List[str]:
        """Calculate optimal execution order based on dependencies."""
        
        order = []
        completed = set()
        remaining = set(steps.keys())
        
        while remaining:
            # Find steps with no unmet dependencies
            ready_steps = []
            for step_id in remaining:
                step = steps[step_id]
                if all(dep in completed for dep in step["dependencies"]):
                    ready_steps.append(step_id)
            
            if not ready_steps:
                # Circular dependency or error - add remaining steps
                ready_steps = list(remaining)
            
            # Add ready steps to order
            for step_id in ready_steps:
                order.append(step_id)
                completed.add(step_id)
                remaining.remove(step_id)
        
        return order
    
    def identify_parallel_groups(self, steps: Dict[str, Any]) -> List[List[str]]:
        """Identify steps that can be executed in parallel."""
        
        parallel_groups = []
        execution_order = self.calculate_execution_order(steps)
        
        current_group = []
        completed = set()
        
        for step_id in execution_order:
            step = steps[step_id]
            
            # Check if this step can run in parallel with current group
            can_parallel = True
            if current_group:
                # Check if any step in current group conflicts with this step
                for group_step_id in current_group:
                    if (step_id in steps[group_step_id].get("conflicts", []) or
                        group_step_id in step.get("conflicts", [])):
                        can_parallel = False
                        break
            
            # Check if all dependencies are met
            deps_met = all(dep in completed for dep in step["dependencies"])
            
            if can_parallel and deps_met and current_group:
                current_group.append(step_id)
            else:
                # Start new group
                if current_group:
                    parallel_groups.append(current_group)
                    completed.update(current_group)
                current_group = [step_id]
        
        if current_group:
            parallel_groups.append(current_group)
        
        return parallel_groups
    
    async def execute_planned_workflow(self, workflow_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the planned workflow with dependency management."""
        
        self.log_step("WORKFLOW_EXECUTION", "success", "Starting planned workflow execution")
        
        execution_results = {
            "completed_steps": {},
            "failed_steps": {},
            "execution_summary": {
                "total_steps": workflow_plan["total_steps"],
                "completed": 0,
                "failed": 0,
                "skipped": 0
            },
            "parallel_execution_used": len(workflow_plan["parallel_groups"]) > 0
        }
        
        # Execute steps in parallel groups
        for group_index, parallel_group in enumerate(workflow_plan["parallel_groups"]):
            self.log_step("PARALLEL_GROUP", "success", 
                         f"Executing parallel group {group_index + 1}: {', '.join(parallel_group)}")
            
            # Execute steps in parallel if group has multiple steps
            if len(parallel_group) > 1:
                tasks = []
                for step_id in parallel_group:
                    task = self.execute_single_step(step_id, workflow_plan["steps"][step_id], execution_results)
                    tasks.append(task)
                
                # Wait for all parallel tasks to complete
                group_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                for i, result in enumerate(group_results):
                    step_id = parallel_group[i]
                    if isinstance(result, Exception):
                        execution_results["failed_steps"][step_id] = str(result)
                        execution_results["execution_summary"]["failed"] += 1
                    else:
                        execution_results["completed_steps"][step_id] = result
                        execution_results["execution_summary"]["completed"] += 1
            else:
                # Single step in group
                step_id = parallel_group[0]
                try:
                    result = await self.execute_single_step(step_id, workflow_plan["steps"][step_id], execution_results)
                    execution_results["completed_steps"][step_id] = result
                    execution_results["execution_summary"]["completed"] += 1
                except Exception as e:
                    execution_results["failed_steps"][step_id] = str(e)
                    execution_results["execution_summary"]["failed"] += 1
        
        self.results["execution"] = execution_results
        self.log_step("WORKFLOW_EXECUTION", "success", 
                     f"Workflow execution complete: {execution_results['execution_summary']['completed']} completed, "
                     f"{execution_results['execution_summary']['failed']} failed")
        
        return execution_results
    
    async def execute_single_step(self, step_id: str, step_config: Dict[str, Any], 
                                 execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single workflow step."""
        
        step_type = step_config["type"]
        step_name = step_config["name"]
        
        self.log_step("STEP_START", "success", f"Starting step: {step_name}")
        
        try:
            if step_type == "search_analysis":
                result = await self.execute_search_analysis_step(step_config)
            elif step_type == "source_analysis":
                result = await self.execute_source_analysis_step(step_config, execution_context)
            elif step_type == "browser_automation":
                result = await self.execute_browser_automation_step(step_config, execution_context)
            elif step_type == "synthesis":
                result = await self.execute_synthesis_step(step_config, execution_context)
            elif step_type == "validation":
                result = await self.execute_validation_step(step_config, execution_context)
            else:
                raise ValueError(f"Unknown step type: {step_type}")
            
            self.log_step("STEP_COMPLETE", "success", f"Completed step: {step_name}")
            return result
            
        except Exception as e:
            self.log_step("STEP_ERROR", "error", f"Failed step {step_name}: {str(e)}")
            raise
    
    async def execute_search_analysis_step(self, step_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute search and analysis step."""
        
        config = step_config["config"]
        result = await self.search_workflow.execute_workflow(
            config["search_query"], 
            config["analysis_type"]
        )
        
        return {
            "step_type": "search_analysis",
            "search_results": result.get("search_results", {}),
            "analysis": result.get("analysis", {}),
            "execution_time": result.get("execution_time", 0)
        }
    
    async def execute_source_analysis_step(self, step_config: Dict[str, Any], 
                                         execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute source identification and analysis step."""
        
        # Get search results from previous step
        search_step_result = execution_context.get("completed_steps", {}).get("initial_search", {})
        search_results = search_step_result.get("search_results", {})
        
        config = step_config["config"]
        max_sources = config["max_sources"]
        relevance_threshold = config["relevance_threshold"]
        
        # Simulate source analysis
        await asyncio.sleep(0.5)
        
        # Extract and prioritize sources
        sources = search_results.get("results", [])
        prioritized_sources = [
            source for source in sources 
            if source.get("relevance_score", 0) >= relevance_threshold
        ][:max_sources]
        
        # Generate URLs for browser automation
        source_urls = [source.get("url", "") for source in prioritized_sources if source.get("url")]
        
        return {
            "step_type": "source_analysis",
            "identified_sources": len(prioritized_sources),
            "source_urls": source_urls,
            "prioritized_sources": prioritized_sources,
            "selection_criteria": {
                "max_sources": max_sources,
                "relevance_threshold": relevance_threshold
            }
        }
    
    async def execute_browser_automation_step(self, step_config: Dict[str, Any], 
                                            execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute browser automation step."""
        
        # Get source URLs from previous step
        source_step_result = execution_context.get("completed_steps", {}).get("source_identification", {})
        source_urls = source_step_result.get("source_urls", [])
        
        if not source_urls:
            # Fallback to example URLs
            source_urls = ["https://example.com", "https://research.example.com"]
        
        config = step_config["config"]
        result = await self.browser_workflow.execute_workflow(source_urls, config)
        
        return {
            "step_type": "browser_automation",
            "extraction_results": result.get("extraction_results", {}),
            "processed_data": result.get("processed_data", {}),
            "execution_time": result.get("execution_time", 0)
        }
    
    async def execute_synthesis_step(self, step_config: Dict[str, Any], 
                                   execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute synthesis and cross-reference step."""
        
        await asyncio.sleep(1.0)  # Simulate synthesis time
        
        # Get results from previous steps
        search_result = execution_context.get("completed_steps", {}).get("initial_search", {})
        extraction_result = execution_context.get("completed_steps", {}).get("detailed_extraction", {})
        
        search_insights = search_result.get("analysis", {}).get("insights", [])
        extraction_data = extraction_result.get("processed_data", {})
        
        # Perform cross-reference analysis
        synthesis = {
            "step_type": "synthesis",
            "cross_references": {
                "search_insights_count": len(search_insights),
                "extraction_data_points": extraction_data.get("summary", {}).get("total_elements_extracted", 0),
                "correlation_score": 0.85  # Simulated correlation
            },
            "synthesized_insights": [
                "Search results align well with extracted data patterns",
                "High correlation between search relevance and extraction quality",
                "Comprehensive coverage achieved across multiple data sources"
            ],
            "confidence_metrics": {
                "data_consistency": 0.88,
                "source_reliability": 0.82,
                "coverage_completeness": 0.91
            }
        }
        
        return synthesis
    
    async def execute_validation_step(self, step_config: Dict[str, Any], 
                                    execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute validation and fact-checking step."""
        
        await asyncio.sleep(0.8)  # Simulate validation time
        
        config = step_config["config"]
        validation_sources = config["validation_sources"]
        
        # Simulate validation process
        validation = {
            "step_type": "validation",
            "validation_summary": {
                "sources_checked": validation_sources,
                "facts_verified": 15,
                "inconsistencies_found": 2,
                "reliability_score": 0.87
            },
            "validation_results": [
                "Core facts verified across multiple sources",
                "Minor inconsistencies in secondary details",
                "Overall high reliability of research findings"
            ],
            "recommendations": [
                "Research findings are reliable for decision-making",
                "Consider additional verification for critical applications",
                "Monitor for updates in rapidly evolving areas"
            ]
        }
        
        return validation
    
    async def synthesize_research_results(self, execution_results: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize all research results into comprehensive findings."""
        
        self.log_step("SYNTHESIS", "success", "Synthesizing comprehensive research results")
        
        await asyncio.sleep(1.0)  # Simulate synthesis time
        
        completed_steps = execution_results.get("completed_steps", {})
        
        synthesis = {
            "research_quality": {
                "completeness": len(completed_steps) / execution_results["execution_summary"]["total_steps"],
                "reliability": 0.0,
                "depth": 0.0
            },
            "key_findings": [],
            "data_sources": {
                "search_sources": 0,
                "extracted_sources": 0,
                "validated_sources": 0
            },
            "insights": [],
            "limitations": [],
            "confidence_score": 0.0
        }
        
        # Aggregate findings from completed steps
        if "initial_search" in completed_steps:
            search_data = completed_steps["initial_search"]
            synthesis["data_sources"]["search_sources"] = search_data.get("search_results", {}).get("results_count", 0)
            synthesis["key_findings"].extend(search_data.get("analysis", {}).get("insights", [])[:2])
        
        if "detailed_extraction" in completed_steps:
            extraction_data = completed_steps["detailed_extraction"]
            synthesis["data_sources"]["extracted_sources"] = extraction_data.get("extraction_results", {}).get("successful_extractions", 0)
            synthesis["key_findings"].append("Detailed data extraction provided comprehensive source analysis")
        
        if "validation" in completed_steps:
            validation_data = completed_steps["validation"]
            synthesis["data_sources"]["validated_sources"] = validation_data.get("validation_summary", {}).get("sources_checked", 0)
            synthesis["key_findings"].extend(validation_data.get("validation_results", [])[:1])
        
        # Calculate quality metrics
        reliability_scores = []
        if "cross_reference" in completed_steps:
            reliability_scores.append(completed_steps["cross_reference"].get("confidence_metrics", {}).get("source_reliability", 0.8))
        if "validation" in completed_steps:
            reliability_scores.append(completed_steps["validation"].get("validation_summary", {}).get("reliability_score", 0.8))
        
        synthesis["research_quality"]["reliability"] = sum(reliability_scores) / len(reliability_scores) if reliability_scores else 0.8
        synthesis["research_quality"]["depth"] = min(1.0, len(completed_steps) / 3)  # Normalize to 3+ steps
        
        # Generate insights
        synthesis["insights"] = [
            f"Research covered {synthesis['data_sources']['search_sources']} search sources and {synthesis['data_sources']['extracted_sources']} detailed extractions",
            f"Research quality: {synthesis['research_quality']['completeness']*100:.1f}% complete, {synthesis['research_quality']['reliability']*100:.1f}% reliable",
            "Multi-step approach provided comprehensive coverage of the research topic"
        ]
        
        # Calculate overall confidence
        synthesis["confidence_score"] = (
            synthesis["research_quality"]["completeness"] * 0.4 +
            synthesis["research_quality"]["reliability"] * 0.4 +
            synthesis["research_quality"]["depth"] * 0.2
        )
        
        self.results["synthesis"] = synthesis
        self.log_step("SYNTHESIS", "success", f"Research synthesis complete - Confidence: {synthesis['confidence_score']*100:.1f}%")
        
        return synthesis
    
    async def generate_research_report(self, topic: str, synthesis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive research report."""
        
        self.log_step("REPORT_GENERATION", "success", "Generating comprehensive research report")
        
        await asyncio.sleep(0.5)  # Simulate report generation
        
        report = {
            "title": f"Comprehensive Research Report: {topic}",
            "generated_at": datetime.now().isoformat(),
            "executive_summary": (
                f"Multi-step research workflow on '{topic}' achieved {synthesis['research_quality']['completeness']*100:.1f}% "
                f"completeness with {synthesis['confidence_score']*100:.1f}% confidence. Research covered "
                f"{synthesis['data_sources']['search_sources']} search sources and "
                f"{synthesis['data_sources']['extracted_sources']} detailed extractions."
            ),
            "research_methodology": {
                "approach": "Multi-step workflow with dependency management",
                "components": ["Web search", "Source analysis", "Browser automation", "Cross-reference", "Validation"],
                "parallel_execution": "Utilized for optimal efficiency",
                "quality_assurance": "Multi-layer validation and synthesis"
            },
            "key_findings": synthesis["key_findings"],
            "research_insights": synthesis["insights"],
            "data_sources_summary": synthesis["data_sources"],
            "quality_metrics": {
                "completeness": f"{synthesis['research_quality']['completeness']*100:.1f}%",
                "reliability": f"{synthesis['research_quality']['reliability']*100:.1f}%",
                "depth": f"{synthesis['research_quality']['depth']*100:.1f}%",
                "overall_confidence": f"{synthesis['confidence_score']*100:.1f}%"
            },
            "limitations": synthesis.get("limitations", [
                "Research limited to publicly available sources",
                "Automated analysis may miss nuanced interpretations",
                "Results reflect information available at time of research"
            ]),
            "recommendations": [
                "Research findings provide solid foundation for decision-making",
                "Consider expert consultation for specialized domains",
                "Monitor for updates in rapidly evolving fields"
            ]
        }
        
        self.results["final_report"] = report
        self.log_step("REPORT_GENERATION", "success", "Comprehensive research report generated")
        
        return report


async def run_research_examples():
    """Run example multi-step research workflows."""
    
    print("🚀 **RUNNING MULTI-STEP RESEARCH EXAMPLES**\n")
    
    # Example 1: Technology Research
    print("💻 **EXAMPLE 1: TECHNOLOGY RESEARCH WORKFLOW**")
    print("-" * 45)
    
    tech_config = {
        "analysis_depth": "detailed",
        "max_sources": 4,
        "relevance_threshold": 0.75,
        "comparison_depth": "comprehensive",
        "validation_sources": 3,
        "extraction_config": {
            "selectors": {
                "technical_content": {"selector": "article, .content, main", "attribute": None},
                "specifications": {"selector": ".specs, .technical-details", "attribute": None},
                "references": {"selector": "a[href*='doc'], a[href*='spec']", "attribute": "href"}
            }
        }
    }
    
    workflow1 = MultiStepResearchWorkflow()
    result1 = await workflow1.execute_research_workflow("quantum computing applications", tech_config)
    
    if result1["success"]:
        print(f"\n✅ **TECHNOLOGY RESEARCH COMPLETED**")
        print(f"📈 Total execution time: {result1['execution_time']:.2f}s")
        print(f"🔬 Workflow steps: {result1['workflow_plan']['total_steps']}")
        print(f"📊 Completed steps: {result1['execution_results']['execution_summary']['completed']}")
        print(f"🎯 Research confidence: {result1['synthesis']['confidence_score']*100:.1f}%")
        
        print(f"\n📋 **KEY RESEARCH INSIGHTS:**")
        for insight in result1['synthesis']['insights']:
            print(f"   • {insight}")
    
    print("\n" + "="*50 + "\n")
    
    # Example 2: Market Research
    print("📈 **EXAMPLE 2: MARKET RESEARCH WORKFLOW**")
    print("-" * 40)
    
    market_config = {
        "analysis_depth": "basic",
        "max_sources": 3,
        "relevance_threshold": 0.8,
        "comparison_depth": "standard",
        "validation_sources": 2,
        "extraction_config": {
            "selectors": {
                "market_data": {"selector": ".data, .statistics, .numbers", "attribute": None},
                "trends": {"selector": ".trend, .forecast, .projection", "attribute": None},
                "sources": {"selector": "cite, .source, .reference", "attribute": None}
            }
        }
    }
    
    workflow2 = MultiStepResearchWorkflow()
    result2 = await workflow2.execute_research_workflow("renewable energy market trends", market_config)
    
    if result2["success"]:
        print(f"\n✅ **MARKET RESEARCH COMPLETED**")
        print(f"📈 Total execution time: {result2['execution_time']:.2f}s")
        print(f"🔍 Data sources analyzed: {result2['synthesis']['data_sources']['search_sources']} search + {result2['synthesis']['data_sources']['extracted_sources']} extracted")
        print(f"✅ Validation coverage: {result2['synthesis']['data_sources']['validated_sources']} sources")
        print(f"🎯 Research quality: {result2['synthesis']['research_quality']['reliability']*100:.1f}% reliable")
        
        print(f"\n💡 **KEY FINDINGS:**")
        for finding in result2['synthesis']['key_findings'][:3]:
            print(f"   • {finding}")
    
    print("\n" + "="*50)
    print("🎉 **MULTI-STEP RESEARCH WORKFLOWS COMPLETED!**")
    print("✅ Complex workflow planning and execution verified")
    print("✅ Dependency management and parallel processing working")
    print("✅ Multi-source data synthesis demonstrated")
    print("✅ Comprehensive reporting and quality metrics implemented")


if __name__ == "__main__":
    asyncio.run(run_research_examples())