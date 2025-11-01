"""Configuration management system with feature toggles and validation."""

import os
import json
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import logging
from datetime import datetime

# Optional YAML support
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

logger = logging.getLogger(__name__)


@dataclass
class FeatureConfig:
    """Configuration for individual features."""
    enabled: bool = True
    version: str = "1.0.0"
    dependencies: List[str] = None
    settings: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.settings is None:
            self.settings = {}


@dataclass
class AgentConfig:
    """Core agent configuration."""
    default_provider: str = "mock"
    max_retries: int = 3
    timeout: int = 30
    enable_logging: bool = True
    log_level: str = "INFO"
    
    # Feature toggles
    features: Dict[str, FeatureConfig] = None
    
    def __post_init__(self):
        if self.features is None:
            self.features = {
                "openai_patterns": FeatureConfig(
                    enabled=True,
                    version="1.0.0",
                    dependencies=[],
                    settings={
                        "enable_structured_responses": True,
                        "enable_conversation_management": True,
                        "enable_performance_tracking": True
                    }
                ),
                "workflow_engine": FeatureConfig(
                    enabled=True,
                    version="1.0.0",
                    dependencies=["openai_patterns"],
                    settings={
                        "enable_parallel_execution": True,
                        "max_concurrent_steps": 3,
                        "enable_dependency_analysis": True
                    }
                ),
                "mcp_integration": FeatureConfig(
                    enabled=False,  # Disabled by default for stability
                    version="1.0.0",
                    dependencies=[],
                    settings={
                        "auto_discover_servers": False,
                        "connection_timeout": 10,
                        "max_retries": 2
                    }
                ),
                "enhanced_conversations": FeatureConfig(
                    enabled=True,
                    version="1.0.0",
                    dependencies=["openai_patterns"],
                    settings={
                        "enable_multi_threading": True,
                        "enable_memory_optimization": True,
                        "max_conversation_history": 1000
                    }
                ),
                "browser_automation": FeatureConfig(
                    enabled=True,
                    version="1.0.0",
                    dependencies=[],
                    settings={
                        "headless": True,
                        "timeout": 30,
                        "max_concurrent_browsers": 2
                    }
                ),
                "advanced_analytics": FeatureConfig(
                    enabled=True,
                    version="1.0.0",
                    dependencies=["openai_patterns"],
                    settings={
                        "enable_performance_metrics": True,
                        "enable_usage_tracking": True,
                        "retention_days": 30
                    }
                )
            }


class ConfigurationManager:
    """Manages application configuration with feature toggles and validation."""
    
    def __init__(self, config_dir: str = ".kiro/config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.config_file = self.config_dir / "agent_config.json"
        self.backup_dir = self.config_dir / "backups"
        self.backup_dir.mkdir(exist_ok=True)
        
        self._config: Optional[AgentConfig] = None
        self._validation_errors: List[str] = []
        
        # Load configuration
        self.load_configuration()
    
    def load_configuration(self) -> AgentConfig:
        """Load configuration from file or create default."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    config_data = json.load(f)
                
                # Convert features dict to FeatureConfig objects
                if 'features' in config_data:
                    features = {}
                    for name, feature_data in config_data['features'].items():
                        features[name] = FeatureConfig(**feature_data)
                    config_data['features'] = features
                
                self._config = AgentConfig(**config_data)
                logger.info(f"Configuration loaded from {self.config_file}")
            else:
                self._config = AgentConfig()
                self.save_configuration()
                logger.info("Default configuration created")
            
            # Validate configuration
            self.validate_configuration()
            
            return self._config
            
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            self._config = AgentConfig()
            return self._config
    
    def save_configuration(self, backup: bool = True) -> bool:
        """Save current configuration to file."""
        try:
            if backup and self.config_file.exists():
                self._create_backup()
            
            # Convert FeatureConfig objects to dicts
            config_dict = asdict(self._config)
            
            with open(self.config_file, 'w') as f:
                json.dump(config_dict, f, indent=2, default=str)
            
            logger.info(f"Configuration saved to {self.config_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            return False
    
    def _create_backup(self):
        """Create a backup of the current configuration."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"agent_config_{timestamp}.json"
        
        try:
            import shutil
            shutil.copy2(self.config_file, backup_file)
            logger.info(f"Configuration backup created: {backup_file}")
        except Exception as e:
            logger.warning(f"Failed to create backup: {e}")
    
    def validate_configuration(self) -> bool:
        """Validate the current configuration."""
        self._validation_errors = []
        
        if not self._config:
            self._validation_errors.append("No configuration loaded")
            return False
        
        # Validate basic settings
        if self._config.max_retries < 0:
            self._validation_errors.append("max_retries must be non-negative")
        
        if self._config.timeout <= 0:
            self._validation_errors.append("timeout must be positive")
        
        if self._config.log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            self._validation_errors.append("Invalid log_level")
        
        # Validate feature dependencies
        self._validate_feature_dependencies()
        
        # Validate feature settings
        self._validate_feature_settings()
        
        if self._validation_errors:
            logger.warning(f"Configuration validation errors: {self._validation_errors}")
            return False
        
        logger.info("Configuration validation passed")
        return True
    
    def _validate_feature_dependencies(self):
        """Validate feature dependencies."""
        for feature_name, feature_config in self._config.features.items():
            if not feature_config.enabled:
                continue
            
            for dependency in feature_config.dependencies:
                if dependency not in self._config.features:
                    self._validation_errors.append(
                        f"Feature '{feature_name}' depends on unknown feature '{dependency}'"
                    )
                elif not self._config.features[dependency].enabled:
                    self._validation_errors.append(
                        f"Feature '{feature_name}' depends on disabled feature '{dependency}'"
                    )
    
    def _validate_feature_settings(self):
        """Validate feature-specific settings."""
        for feature_name, feature_config in self._config.features.items():
            if feature_name == "workflow_engine" and feature_config.enabled:
                settings = feature_config.settings
                if settings.get("max_concurrent_steps", 1) <= 0:
                    self._validation_errors.append(
                        "workflow_engine.max_concurrent_steps must be positive"
                    )
            
            elif feature_name == "enhanced_conversations" and feature_config.enabled:
                settings = feature_config.settings
                if settings.get("max_conversation_history", 1) <= 0:
                    self._validation_errors.append(
                        "enhanced_conversations.max_conversation_history must be positive"
                    )
            
            elif feature_name == "browser_automation" and feature_config.enabled:
                settings = feature_config.settings
                if settings.get("max_concurrent_browsers", 1) <= 0:
                    self._validation_errors.append(
                        "browser_automation.max_concurrent_browsers must be positive"
                    )
    
    def get_configuration(self) -> AgentConfig:
        """Get the current configuration."""
        return self._config
    
    def get_validation_errors(self) -> List[str]:
        """Get current validation errors."""
        return self._validation_errors.copy()
    
    def is_feature_enabled(self, feature_name: str) -> bool:
        """Check if a feature is enabled."""
        if not self._config or feature_name not in self._config.features:
            return False
        
        feature = self._config.features[feature_name]
        if not feature.enabled:
            return False
        
        # Check dependencies
        for dependency in feature.dependencies:
            if not self.is_feature_enabled(dependency):
                return False
        
        return True
    
    def enable_feature(self, feature_name: str, save: bool = True) -> bool:
        """Enable a feature and its dependencies."""
        if feature_name not in self._config.features:
            logger.error(f"Unknown feature: {feature_name}")
            return False
        
        feature = self._config.features[feature_name]
        
        # Enable dependencies first
        for dependency in feature.dependencies:
            if not self.enable_feature(dependency, save=False):
                logger.error(f"Failed to enable dependency: {dependency}")
                return False
        
        # Enable the feature
        feature.enabled = True
        logger.info(f"Feature enabled: {feature_name}")
        
        if save:
            return self.save_configuration()
        
        return True
    
    def disable_feature(self, feature_name: str, save: bool = True) -> bool:
        """Disable a feature and dependent features."""
        if feature_name not in self._config.features:
            logger.error(f"Unknown feature: {feature_name}")
            return False
        
        # Find and disable dependent features
        dependent_features = []
        for name, feature in self._config.features.items():
            if feature_name in feature.dependencies and feature.enabled:
                dependent_features.append(name)
        
        for dependent in dependent_features:
            self.disable_feature(dependent, save=False)
            logger.info(f"Disabled dependent feature: {dependent}")
        
        # Disable the feature
        self._config.features[feature_name].enabled = False
        logger.info(f"Feature disabled: {feature_name}")
        
        if save:
            return self.save_configuration()
        
        return True
    
    def get_feature_settings(self, feature_name: str) -> Dict[str, Any]:
        """Get settings for a specific feature."""
        if feature_name not in self._config.features:
            return {}
        
        return self._config.features[feature_name].settings.copy()
    
    def update_feature_settings(self, feature_name: str, settings: Dict[str, Any], save: bool = True) -> bool:
        """Update settings for a specific feature."""
        if feature_name not in self._config.features:
            logger.error(f"Unknown feature: {feature_name}")
            return False
        
        self._config.features[feature_name].settings.update(settings)
        logger.info(f"Updated settings for feature: {feature_name}")
        
        # Re-validate configuration
        if not self.validate_configuration():
            logger.error("Configuration validation failed after settings update")
            return False
        
        if save:
            return self.save_configuration()
        
        return True
    
    def get_feature_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all features."""
        status = {}
        
        for feature_name, feature_config in self._config.features.items():
            status[feature_name] = {
                "enabled": feature_config.enabled,
                "version": feature_config.version,
                "dependencies": feature_config.dependencies,
                "dependencies_met": all(
                    self.is_feature_enabled(dep) for dep in feature_config.dependencies
                ),
                "settings_count": len(feature_config.settings)
            }
        
        return status
    
    def migrate_configuration(self, from_version: str, to_version: str) -> bool:
        """Migrate configuration between versions."""
        logger.info(f"Migrating configuration from {from_version} to {to_version}")
        
        try:
            # Create backup before migration
            self._create_backup()
            
            # Version-specific migration logic
            if from_version == "0.9.0" and to_version == "1.0.0":
                self._migrate_v0_9_to_v1_0()
            
            # Update version in all features
            for feature in self._config.features.values():
                feature.version = to_version
            
            # Validate after migration
            if not self.validate_configuration():
                logger.error("Configuration validation failed after migration")
                return False
            
            # Save migrated configuration
            return self.save_configuration()
            
        except Exception as e:
            logger.error(f"Configuration migration failed: {e}")
            return False
    
    def _migrate_v0_9_to_v1_0(self):
        """Migrate from version 0.9.0 to 1.0.0."""
        # Example migration: Add new features that didn't exist in 0.9.0
        if "advanced_analytics" not in self._config.features:
            self._config.features["advanced_analytics"] = FeatureConfig(
                enabled=True,
                version="1.0.0",
                dependencies=["openai_patterns"],
                settings={
                    "enable_performance_metrics": True,
                    "enable_usage_tracking": True,
                    "retention_days": 30
                }
            )
        
        # Update existing feature settings
        if "workflow_engine" in self._config.features:
            workflow_settings = self._config.features["workflow_engine"].settings
            if "enable_dependency_analysis" not in workflow_settings:
                workflow_settings["enable_dependency_analysis"] = True
    
    def export_configuration(self, format: str = "json") -> str:
        """Export configuration in specified format."""
        config_dict = asdict(self._config)
        
        if format.lower() == "json":
            return json.dumps(config_dict, indent=2, default=str)
        elif format.lower() == "yaml":
            if not YAML_AVAILABLE:
                raise ValueError("YAML support not available. Install PyYAML: pip install pyyaml")
            return yaml.dump(config_dict, default_flow_style=False)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def import_configuration(self, config_data: str, format: str = "json", validate: bool = True) -> bool:
        """Import configuration from string data."""
        try:
            if format.lower() == "json":
                data = json.loads(config_data)
            elif format.lower() == "yaml":
                if not YAML_AVAILABLE:
                    raise ValueError("YAML support not available. Install PyYAML: pip install pyyaml")
                data = yaml.safe_load(config_data)
            else:
                raise ValueError(f"Unsupported import format: {format}")
            
            # Create backup before import
            self._create_backup()
            
            # Convert features dict to FeatureConfig objects
            if 'features' in data:
                features = {}
                for name, feature_data in data['features'].items():
                    features[name] = FeatureConfig(**feature_data)
                data['features'] = features
            
            # Update configuration
            self._config = AgentConfig(**data)
            
            if validate and not self.validate_configuration():
                logger.error("Imported configuration failed validation")
                return False
            
            return self.save_configuration()
            
        except Exception as e:
            logger.error(f"Configuration import failed: {e}")
            return False
    
    def reset_to_defaults(self) -> bool:
        """Reset configuration to default values."""
        try:
            self._create_backup()
            self._config = AgentConfig()
            logger.info("Configuration reset to defaults")
            return self.save_configuration()
        except Exception as e:
            logger.error(f"Failed to reset configuration: {e}")
            return False
    
    def get_configuration_summary(self) -> Dict[str, Any]:
        """Get a summary of the current configuration."""
        enabled_features = [name for name, config in self._config.features.items() if config.enabled]
        disabled_features = [name for name, config in self._config.features.items() if not config.enabled]
        
        return {
            "config_file": str(self.config_file),
            "last_modified": datetime.fromtimestamp(self.config_file.stat().st_mtime).isoformat() if self.config_file.exists() else None,
            "validation_status": "valid" if not self._validation_errors else "invalid",
            "validation_errors": self._validation_errors,
            "total_features": len(self._config.features),
            "enabled_features": enabled_features,
            "disabled_features": disabled_features,
            "default_provider": self._config.default_provider,
            "max_retries": self._config.max_retries,
            "timeout": self._config.timeout,
            "logging_enabled": self._config.enable_logging,
            "log_level": self._config.log_level
        }


# Global configuration manager instance
_config_manager: Optional[ConfigurationManager] = None


def get_config_manager() -> ConfigurationManager:
    """Get the global configuration manager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigurationManager()
    return _config_manager


def is_feature_enabled(feature_name: str) -> bool:
    """Check if a feature is enabled (convenience function)."""
    return get_config_manager().is_feature_enabled(feature_name)


def get_feature_settings(feature_name: str) -> Dict[str, Any]:
    """Get feature settings (convenience function)."""
    return get_config_manager().get_feature_settings(feature_name)