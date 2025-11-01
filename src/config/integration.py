"""Integration layer for configuration management with existing components."""

import logging
from typing import Dict, Any, Optional, Type
from functools import wraps

from .manager import get_config_manager, is_feature_enabled, get_feature_settings

logger = logging.getLogger(__name__)


def require_feature(feature_name: str, fallback_return=None):
    """Decorator to require a feature to be enabled."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not is_feature_enabled(feature_name):
                logger.warning(f"Feature '{feature_name}' is disabled, skipping {func.__name__}")
                return fallback_return
            return func(*args, **kwargs)
        return wrapper
    return decorator


def feature_settings(feature_name: str):
    """Decorator to inject feature settings as kwargs."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            settings = get_feature_settings(feature_name)
            kwargs.update(settings)
            return func(*args, **kwargs)
        return wrapper
    return decorator


class ConfigurableComponent:
    """Base class for components that use configuration."""
    
    def __init__(self, feature_name: str):
        self.feature_name = feature_name
        self.config_manager = get_config_manager()
        self._settings_cache = {}
        self._last_config_check = 0
    
    def is_enabled(self) -> bool:
        """Check if this component's feature is enabled."""
        return self.config_manager.is_feature_enabled(self.feature_name)
    
    def get_settings(self, use_cache: bool = True) -> Dict[str, Any]:
        """Get settings for this component's feature."""
        if not use_cache or not self._settings_cache:
            self._settings_cache = self.config_manager.get_feature_settings(self.feature_name)
        return self._settings_cache.copy()
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a specific setting value."""
        settings = self.get_settings()
        return settings.get(key, default)
    
    def update_settings(self, settings: Dict[str, Any]) -> bool:
        """Update settings for this component's feature."""
        success = self.config_manager.update_feature_settings(self.feature_name, settings)
        if success:
            self._settings_cache.clear()  # Clear cache to force reload
        return success
    
    def validate_settings(self) -> bool:
        """Validate current settings (override in subclasses)."""
        return True


class EnhancedAgentConfig(ConfigurableComponent):
    """Configuration integration for enhanced agents."""
    
    def __init__(self):
        super().__init__("openai_patterns")
    
    def should_enable_structured_responses(self) -> bool:
        """Check if structured responses should be enabled."""
        return self.get_setting("enable_structured_responses", True)
    
    def should_enable_conversation_management(self) -> bool:
        """Check if conversation management should be enabled."""
        return self.get_setting("enable_conversation_management", True)
    
    def should_enable_performance_tracking(self) -> bool:
        """Check if performance tracking should be enabled."""
        return self.get_setting("enable_performance_tracking", True)


class WorkflowEngineConfig(ConfigurableComponent):
    """Configuration integration for workflow engine."""
    
    def __init__(self):
        super().__init__("workflow_engine")
    
    def should_enable_parallel_execution(self) -> bool:
        """Check if parallel execution should be enabled."""
        return self.get_setting("enable_parallel_execution", True)
    
    def get_max_concurrent_steps(self) -> int:
        """Get maximum concurrent steps."""
        return self.get_setting("max_concurrent_steps", 3)
    
    def should_enable_dependency_analysis(self) -> bool:
        """Check if dependency analysis should be enabled."""
        return self.get_setting("enable_dependency_analysis", True)
    
    def validate_settings(self) -> bool:
        """Validate workflow engine settings."""
        max_concurrent = self.get_setting("max_concurrent_steps", 3)
        if max_concurrent <= 0:
            logger.error("max_concurrent_steps must be positive")
            return False
        return True


class MCPIntegrationConfig(ConfigurableComponent):
    """Configuration integration for MCP integration."""
    
    def __init__(self):
        super().__init__("mcp_integration")
    
    def should_auto_discover_servers(self) -> bool:
        """Check if MCP servers should be auto-discovered."""
        return self.get_setting("auto_discover_servers", False)
    
    def get_connection_timeout(self) -> int:
        """Get MCP connection timeout."""
        return self.get_setting("connection_timeout", 10)
    
    def get_max_retries(self) -> int:
        """Get maximum MCP connection retries."""
        return self.get_setting("max_retries", 2)


class ConversationConfig(ConfigurableComponent):
    """Configuration integration for enhanced conversations."""
    
    def __init__(self):
        super().__init__("enhanced_conversations")
    
    def should_enable_multi_threading(self) -> bool:
        """Check if multi-threading should be enabled."""
        return self.get_setting("enable_multi_threading", True)
    
    def should_enable_memory_optimization(self) -> bool:
        """Check if memory optimization should be enabled."""
        return self.get_setting("enable_memory_optimization", True)
    
    def get_max_conversation_history(self) -> int:
        """Get maximum conversation history length."""
        return self.get_setting("max_conversation_history", 1000)
    
    def validate_settings(self) -> bool:
        """Validate conversation settings."""
        max_history = self.get_setting("max_conversation_history", 1000)
        if max_history <= 0:
            logger.error("max_conversation_history must be positive")
            return False
        return True


class BrowserAutomationConfig(ConfigurableComponent):
    """Configuration integration for browser automation."""
    
    def __init__(self):
        super().__init__("browser_automation")
    
    def should_run_headless(self) -> bool:
        """Check if browser should run in headless mode."""
        return self.get_setting("headless", True)
    
    def get_timeout(self) -> int:
        """Get browser operation timeout."""
        return self.get_setting("timeout", 30)
    
    def get_max_concurrent_browsers(self) -> int:
        """Get maximum concurrent browsers."""
        return self.get_setting("max_concurrent_browsers", 2)
    
    def validate_settings(self) -> bool:
        """Validate browser automation settings."""
        timeout = self.get_setting("timeout", 30)
        max_browsers = self.get_setting("max_concurrent_browsers", 2)
        
        if timeout <= 0:
            logger.error("timeout must be positive")
            return False
        
        if max_browsers <= 0:
            logger.error("max_concurrent_browsers must be positive")
            return False
        
        return True


class AnalyticsConfig(ConfigurableComponent):
    """Configuration integration for advanced analytics."""
    
    def __init__(self):
        super().__init__("advanced_analytics")
    
    def should_enable_performance_metrics(self) -> bool:
        """Check if performance metrics should be enabled."""
        return self.get_setting("enable_performance_metrics", True)
    
    def should_enable_usage_tracking(self) -> bool:
        """Check if usage tracking should be enabled."""
        return self.get_setting("enable_usage_tracking", True)
    
    def get_retention_days(self) -> int:
        """Get data retention period in days."""
        return self.get_setting("retention_days", 30)


def create_agent_with_config(agent_class: Type, **kwargs) -> Any:
    """Create an agent instance with configuration applied."""
    config_manager = get_config_manager()
    agent_config = config_manager.get_configuration()
    
    # Apply global agent settings
    kwargs.setdefault('llm_provider', agent_config.default_provider)
    kwargs.setdefault('max_retries', agent_config.max_retries)
    kwargs.setdefault('timeout', agent_config.timeout)
    
    # Apply feature-specific settings
    enhanced_config = EnhancedAgentConfig()
    if enhanced_config.is_enabled():
        kwargs.setdefault('enable_structured_responses', enhanced_config.should_enable_structured_responses())
        kwargs.setdefault('enable_conversation_management', enhanced_config.should_enable_conversation_management())
        kwargs.setdefault('enable_performance_tracking', enhanced_config.should_enable_performance_tracking())
    
    workflow_config = WorkflowEngineConfig()
    if workflow_config.is_enabled():
        kwargs.setdefault('enable_workflows', True)
        kwargs.setdefault('max_concurrent_steps', workflow_config.get_max_concurrent_steps())
        kwargs.setdefault('enable_parallel_execution', workflow_config.should_enable_parallel_execution())
    
    mcp_config = MCPIntegrationConfig()
    if mcp_config.is_enabled():
        kwargs.setdefault('enable_mcp', True)
        kwargs.setdefault('mcp_connection_timeout', mcp_config.get_connection_timeout())
        kwargs.setdefault('mcp_max_retries', mcp_config.get_max_retries())
    else:
        kwargs.setdefault('enable_mcp', False)
    
    return agent_class(**kwargs)


def apply_logging_config():
    """Apply logging configuration from settings."""
    config_manager = get_config_manager()
    agent_config = config_manager.get_configuration()
    
    if agent_config.enable_logging:
        logging.basicConfig(
            level=getattr(logging, agent_config.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        logger.info(f"Logging configured: level={agent_config.log_level}")
    else:
        logging.disable(logging.CRITICAL)
        logger.info("Logging disabled")


def get_component_config(component_name: str) -> ConfigurableComponent:
    """Get configuration for a specific component."""
    config_classes = {
        "enhanced_agent": EnhancedAgentConfig,
        "workflow_engine": WorkflowEngineConfig,
        "mcp_integration": MCPIntegrationConfig,
        "conversations": ConversationConfig,
        "browser_automation": BrowserAutomationConfig,
        "analytics": AnalyticsConfig
    }
    
    config_class = config_classes.get(component_name)
    if not config_class:
        raise ValueError(f"Unknown component: {component_name}")
    
    return config_class()


def validate_all_components() -> Dict[str, bool]:
    """Validate configuration for all components."""
    results = {}
    
    components = [
        "enhanced_agent",
        "workflow_engine", 
        "mcp_integration",
        "conversations",
        "browser_automation",
        "analytics"
    ]
    
    for component_name in components:
        try:
            component_config = get_component_config(component_name)
            if component_config.is_enabled():
                results[component_name] = component_config.validate_settings()
            else:
                results[component_name] = True  # Disabled components are considered valid
        except Exception as e:
            logger.error(f"Error validating {component_name}: {e}")
            results[component_name] = False
    
    return results


# Initialize logging on import
apply_logging_config()