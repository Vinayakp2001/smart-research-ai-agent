"""Command-line interface for configuration management."""

import argparse
import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from config.manager import ConfigurationManager, get_config_manager


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="LLM Agent Configuration Management CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python config_cli.py status                    # Show configuration status
  python config_cli.py enable workflow_engine   # Enable workflow engine
  python config_cli.py disable mcp_integration  # Disable MCP integration
  python config_cli.py validate                 # Validate configuration
  python config_cli.py export --format json     # Export configuration
  python config_cli.py reset                    # Reset to defaults
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Show configuration status')
    status_parser.add_argument('--detailed', action='store_true', help='Show detailed status')
    
    # Enable feature command
    enable_parser = subparsers.add_parser('enable', help='Enable a feature')
    enable_parser.add_argument('feature', help='Feature name to enable')
    
    # Disable feature command
    disable_parser = subparsers.add_parser('disable', help='Disable a feature')
    disable_parser.add_argument('feature', help='Feature name to disable')
    
    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate configuration')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export configuration')
    export_parser.add_argument('--format', choices=['json', 'yaml'], default='json', help='Export format')
    export_parser.add_argument('--output', help='Output file (default: stdout)')
    
    # Import command
    import_parser = subparsers.add_parser('import', help='Import configuration')
    import_parser.add_argument('file', help='Configuration file to import')
    import_parser.add_argument('--format', choices=['json', 'yaml'], help='Import format (auto-detected if not specified)')
    import_parser.add_argument('--no-validate', action='store_true', help='Skip validation')
    
    # Reset command
    reset_parser = subparsers.add_parser('reset', help='Reset configuration to defaults')
    reset_parser.add_argument('--confirm', action='store_true', help='Confirm reset without prompt')
    
    # Settings command
    settings_parser = subparsers.add_parser('settings', help='Manage feature settings')
    settings_subparsers = settings_parser.add_subparsers(dest='settings_action')
    
    # Settings get
    get_settings_parser = settings_subparsers.add_parser('get', help='Get feature settings')
    get_settings_parser.add_argument('feature', help='Feature name')
    
    # Settings set
    set_settings_parser = settings_subparsers.add_parser('set', help='Set feature setting')
    set_settings_parser.add_argument('feature', help='Feature name')
    set_settings_parser.add_argument('key', help='Setting key')
    set_settings_parser.add_argument('value', help='Setting value')
    set_settings_parser.add_argument('--type', choices=['str', 'int', 'float', 'bool'], default='str', help='Value type')
    
    # Migrate command
    migrate_parser = subparsers.add_parser('migrate', help='Migrate configuration')
    migrate_parser.add_argument('from_version', help='Source version')
    migrate_parser.add_argument('to_version', help='Target version')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    config_manager = get_config_manager()
    
    try:
        if args.command == 'status':
            handle_status(config_manager, args.detailed)
        elif args.command == 'enable':
            handle_enable(config_manager, args.feature)
        elif args.command == 'disable':
            handle_disable(config_manager, args.feature)
        elif args.command == 'validate':
            handle_validate(config_manager)
        elif args.command == 'export':
            handle_export(config_manager, args.format, args.output)
        elif args.command == 'import':
            handle_import(config_manager, args.file, args.format, not args.no_validate)
        elif args.command == 'reset':
            handle_reset(config_manager, args.confirm)
        elif args.command == 'settings':
            handle_settings(config_manager, args)
        elif args.command == 'migrate':
            handle_migrate(config_manager, args.from_version, args.to_version)
    
    except KeyboardInterrupt:
        print("\nOperation cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def handle_status(config_manager: ConfigurationManager, detailed: bool = False):
    """Handle status command."""
    summary = config_manager.get_configuration_summary()
    
    print("🔧 **LLM Agent Configuration Status**")
    print("=" * 40)
    
    print(f"📁 Config file: {summary['config_file']}")
    print(f"📅 Last modified: {summary['last_modified'] or 'Never'}")
    print(f"✅ Validation: {summary['validation_status']}")
    
    if summary['validation_errors']:
        print(f"❌ Validation errors:")
        for error in summary['validation_errors']:
            print(f"   • {error}")
    
    print(f"\n🤖 **Agent Settings**")
    print(f"   Provider: {summary['default_provider']}")
    print(f"   Max retries: {summary['max_retries']}")
    print(f"   Timeout: {summary['timeout']}s")
    print(f"   Logging: {'enabled' if summary['logging_enabled'] else 'disabled'} ({summary['log_level']})")
    
    print(f"\n🎛️ **Features** ({len(summary['enabled_features'])}/{summary['total_features']} enabled)")
    
    if detailed:
        feature_status = config_manager.get_feature_status()
        for feature_name, status in feature_status.items():
            icon = "✅" if status['enabled'] else "❌"
            deps_status = "✅" if status['dependencies_met'] else "❌" if status['dependencies'] else "➖"
            print(f"   {icon} {feature_name} (v{status['version']}) - Deps: {deps_status}")
            if status['dependencies']:
                print(f"      Dependencies: {', '.join(status['dependencies'])}")
            if status['settings_count'] > 0:
                print(f"      Settings: {status['settings_count']} configured")
    else:
        print(f"   ✅ Enabled: {', '.join(summary['enabled_features'])}")
        if summary['disabled_features']:
            print(f"   ❌ Disabled: {', '.join(summary['disabled_features'])}")


def handle_enable(config_manager: ConfigurationManager, feature: str):
    """Handle enable command."""
    print(f"🔄 Enabling feature: {feature}")
    
    if config_manager.enable_feature(feature):
        print(f"✅ Feature '{feature}' enabled successfully")
        
        # Show any dependencies that were also enabled
        feature_status = config_manager.get_feature_status()
        if feature in feature_status:
            deps = feature_status[feature]['dependencies']
            if deps:
                print(f"📦 Dependencies enabled: {', '.join(deps)}")
    else:
        print(f"❌ Failed to enable feature '{feature}'")
        errors = config_manager.get_validation_errors()
        if errors:
            print("Validation errors:")
            for error in errors:
                print(f"   • {error}")


def handle_disable(config_manager: ConfigurationManager, feature: str):
    """Handle disable command."""
    print(f"🔄 Disabling feature: {feature}")
    
    # Check for dependent features
    feature_status = config_manager.get_feature_status()
    dependent_features = []
    for name, status in feature_status.items():
        if feature in status.get('dependencies', []) and status['enabled']:
            dependent_features.append(name)
    
    if dependent_features:
        print(f"⚠️  Warning: The following features depend on '{feature}' and will also be disabled:")
        for dep in dependent_features:
            print(f"   • {dep}")
        
        confirm = input("Continue? (y/N): ").lower().strip()
        if confirm != 'y':
            print("Operation cancelled.")
            return
    
    if config_manager.disable_feature(feature):
        print(f"✅ Feature '{feature}' disabled successfully")
        if dependent_features:
            print(f"📦 Dependent features disabled: {', '.join(dependent_features)}")
    else:
        print(f"❌ Failed to disable feature '{feature}'")


def handle_validate(config_manager: ConfigurationManager):
    """Handle validate command."""
    print("🔍 Validating configuration...")
    
    if config_manager.validate_configuration():
        print("✅ Configuration is valid")
    else:
        print("❌ Configuration validation failed")
        errors = config_manager.get_validation_errors()
        for error in errors:
            print(f"   • {error}")


def handle_export(config_manager: ConfigurationManager, format: str, output: str = None):
    """Handle export command."""
    print(f"📤 Exporting configuration in {format.upper()} format...")
    
    try:
        config_data = config_manager.export_configuration(format)
        
        if output:
            with open(output, 'w') as f:
                f.write(config_data)
            print(f"✅ Configuration exported to {output}")
        else:
            print(config_data)
    
    except Exception as e:
        print(f"❌ Export failed: {e}")


def handle_import(config_manager: ConfigurationManager, file: str, format: str = None, validate: bool = True):
    """Handle import command."""
    file_path = Path(file)
    
    if not file_path.exists():
        print(f"❌ File not found: {file}")
        return
    
    # Auto-detect format if not specified
    if not format:
        if file_path.suffix.lower() == '.json':
            format = 'json'
        elif file_path.suffix.lower() in ['.yml', '.yaml']:
            format = 'yaml'
        else:
            print("❌ Cannot auto-detect format. Please specify --format")
            return
    
    print(f"📥 Importing configuration from {file} ({format.upper()} format)...")
    
    try:
        with open(file_path, 'r') as f:
            config_data = f.read()
        
        if config_manager.import_configuration(config_data, format, validate):
            print("✅ Configuration imported successfully")
        else:
            print("❌ Import failed")
            if validate:
                errors = config_manager.get_validation_errors()
                for error in errors:
                    print(f"   • {error}")
    
    except Exception as e:
        print(f"❌ Import failed: {e}")


def handle_reset(config_manager: ConfigurationManager, confirm: bool = False):
    """Handle reset command."""
    if not confirm:
        print("⚠️  This will reset all configuration to defaults.")
        confirm_input = input("Are you sure? (y/N): ").lower().strip()
        if confirm_input != 'y':
            print("Operation cancelled.")
            return
    
    print("🔄 Resetting configuration to defaults...")
    
    if config_manager.reset_to_defaults():
        print("✅ Configuration reset to defaults")
    else:
        print("❌ Reset failed")


def handle_settings(config_manager: ConfigurationManager, args):
    """Handle settings command."""
    if args.settings_action == 'get':
        settings = config_manager.get_feature_settings(args.feature)
        if settings:
            print(f"⚙️  Settings for '{args.feature}':")
            print(json.dumps(settings, indent=2))
        else:
            print(f"❌ No settings found for feature '{args.feature}'")
    
    elif args.settings_action == 'set':
        # Convert value to appropriate type
        value = args.value
        if args.type == 'int':
            value = int(value)
        elif args.type == 'float':
            value = float(value)
        elif args.type == 'bool':
            value = value.lower() in ['true', '1', 'yes', 'on']
        
        settings = {args.key: value}
        
        if config_manager.update_feature_settings(args.feature, settings):
            print(f"✅ Setting '{args.key}' updated for feature '{args.feature}'")
        else:
            print(f"❌ Failed to update setting")
    
    else:
        print("❌ Invalid settings action")


def handle_migrate(config_manager: ConfigurationManager, from_version: str, to_version: str):
    """Handle migrate command."""
    print(f"🔄 Migrating configuration from {from_version} to {to_version}...")
    
    if config_manager.migrate_configuration(from_version, to_version):
        print("✅ Configuration migrated successfully")
    else:
        print("❌ Migration failed")


if __name__ == "__main__":
    main()