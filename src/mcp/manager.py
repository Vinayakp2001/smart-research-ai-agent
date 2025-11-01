"""MCP Server Manager for handling server connections and tool discovery."""

import json
import asyncio
import subprocess
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime, timedelta
import time

from .models import MCPServer, MCPTool, MCPServerStatus, MCPToolResult
from .registry import ToolRegistry

logger = logging.getLogger(__name__)


class MCPServerManager:
    """Manages MCP server connections and tool discovery."""
    
    def __init__(self, config_path: str = ".kiro/settings/mcp.json"):
        self.config_path = config_path
        self.servers: Dict[str, MCPServer] = {}
        self.available_tools: Dict[str, MCPTool] = {}
        self.tool_registry = ToolRegistry()
        self._connection_tasks: Dict[str, asyncio.Task] = {}
        self._health_check_task: Optional[asyncio.Task] = None
        self._shutdown = False
        
        # Configuration
        self.max_connection_attempts = 3
        self.connection_timeout = 30
        self.health_check_interval = 60  # seconds
        self.reconnect_delay = 5  # seconds
        
    async def initialize(self) -> None:
        """Initialize the MCP manager by loading configuration and connecting to servers."""
        logger.info("Initializing MCP Server Manager")
        
        try:
            await self.load_configuration()
            await self.connect_all_servers()
            await self.start_health_monitoring()
            logger.info(f"MCP Manager initialized with {len(self.servers)} servers")
        except Exception as e:
            logger.error(f"Failed to initialize MCP Manager: {e}")
            raise
    
    async def load_configuration(self) -> None:
        """Load MCP server configuration from JSON file."""
        config_file = Path(self.config_path)
        
        if not config_file.exists():
            logger.warning(f"MCP config file not found: {self.config_path}")
            return
        
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            servers_config = config.get("mcpServers", {})
            
            for server_name, server_config in servers_config.items():
                server = MCPServer(
                    name=server_name,
                    command=server_config.get("command", ""),
                    args=server_config.get("args", []),
                    env=server_config.get("env", {}),
                    disabled=server_config.get("disabled", False),
                    auto_approve=server_config.get("autoApprove", [])
                )
                
                if server.disabled:
                    server.status = MCPServerStatus.DISABLED
                
                self.servers[server_name] = server
                logger.info(f"Loaded MCP server config: {server_name}")
                
        except Exception as e:
            logger.error(f"Failed to load MCP configuration: {e}")
            raise
    
    async def connect_server(self, server_name: str) -> bool:
        """Connect to a specific MCP server."""
        if server_name not in self.servers:
            logger.error(f"Server not found: {server_name}")
            return False
        
        server = self.servers[server_name]
        
        if server.disabled or server.status == MCPServerStatus.DISABLED:
            logger.info(f"Server {server_name} is disabled, skipping connection")
            return False
        
        if server.status == MCPServerStatus.CONNECTED:
            logger.info(f"Server {server_name} already connected")
            return True
        
        logger.info(f"Connecting to MCP server: {server_name}")
        server.status = MCPServerStatus.CONNECTING
        server.connection_attempts += 1
        
        try:
            # Start the MCP server process
            env = {**server.env} if server.env else {}
            
            # For now, we'll simulate the connection process
            # In a real implementation, this would start the actual MCP server process
            # and establish communication via stdio or other protocols
            
            await asyncio.sleep(1)  # Simulate connection time
            
            # Simulate successful connection
            server.status = MCPServerStatus.CONNECTED
            server.last_connected = datetime.now()
            server.last_error = None
            
            # Discover tools from the server
            await self.discover_server_tools(server_name)
            
            logger.info(f"Successfully connected to MCP server: {server_name}")
            return True
            
        except Exception as e:
            server.status = MCPServerStatus.ERROR
            server.last_error = str(e)
            logger.error(f"Failed to connect to MCP server {server_name}: {e}")
            return False
    
    async def disconnect_server(self, server_name: str) -> None:
        """Disconnect from a specific MCP server."""
        if server_name not in self.servers:
            return
        
        server = self.servers[server_name]
        
        if server.process:
            try:
                server.process.terminate()
                await asyncio.sleep(1)
                if server.process.poll() is None:
                    server.process.kill()
            except Exception as e:
                logger.error(f"Error terminating server process {server_name}: {e}")
        
        server.status = MCPServerStatus.DISCONNECTED
        server.process = None
        server.tools.clear()
        
        # Remove tools from available tools and registry
        tools_to_remove = [name for name, tool in self.available_tools.items() 
                          if tool.server_name == server_name]
        for tool_name in tools_to_remove:
            del self.available_tools[tool_name]
        
        # Remove from tool registry
        self.tool_registry.unregister_server_tools(server_name)
        
        logger.info(f"Disconnected from MCP server: {server_name}")
    
    async def connect_all_servers(self) -> None:
        """Connect to all configured servers."""
        connection_tasks = []
        
        for server_name in self.servers:
            task = asyncio.create_task(self.connect_server(server_name))
            connection_tasks.append(task)
            self._connection_tasks[server_name] = task
        
        if connection_tasks:
            await asyncio.gather(*connection_tasks, return_exceptions=True)
    
    async def discover_server_tools(self, server_name: str) -> None:
        """Discover available tools from a connected MCP server."""
        if server_name not in self.servers:
            return
        
        server = self.servers[server_name]
        
        if server.status != MCPServerStatus.CONNECTED:
            logger.warning(f"Cannot discover tools from disconnected server: {server_name}")
            return
        
        try:
            # In a real implementation, this would query the MCP server for available tools
            # For now, we'll simulate some common tools based on server type
            
            simulated_tools = self._get_simulated_tools(server_name)
            
            server.tools.clear()
            
            for tool_data in simulated_tools:
                tool = MCPTool(
                    name=tool_data["name"],
                    description=tool_data["description"],
                    parameters=tool_data["parameters"],
                    server_name=server_name,
                    auto_approved=tool_data["name"] in server.auto_approve
                )
                
                server.tools.append(tool)
                self.available_tools[tool.name] = tool
                self.tool_registry.register_mcp_tool(tool)
            
            logger.info(f"Discovered {len(server.tools)} tools from server {server_name}")
            
        except Exception as e:
            logger.error(f"Failed to discover tools from server {server_name}: {e}")
    
    def _get_simulated_tools(self, server_name: str) -> List[Dict[str, Any]]:
        """Get simulated tools based on server name (for demonstration)."""
        if "filesystem" in server_name.lower():
            return [
                {
                    "name": "read_file",
                    "description": "Read the contents of a file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Path to the file"}
                        },
                        "required": ["path"]
                    }
                },
                {
                    "name": "list_directory", 
                    "description": "List contents of a directory",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Path to the directory"}
                        },
                        "required": ["path"]
                    }
                }
            ]
        elif "web-search" in server_name.lower():
            return [
                {
                    "name": "search",
                    "description": "Search the web for information",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Search query"},
                            "max_results": {"type": "integer", "description": "Maximum results"}
                        },
                        "required": ["query"]
                    }
                }
            ]
        elif "python" in server_name.lower():
            return [
                {
                    "name": "execute_python",
                    "description": "Execute Python code",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string", "description": "Python code to execute"}
                        },
                        "required": ["code"]
                    }
                }
            ]
        
        return []
    
    async def start_health_monitoring(self) -> None:
        """Start health monitoring for all servers."""
        if self._health_check_task and not self._health_check_task.done():
            return
        
        self._health_check_task = asyncio.create_task(self._health_check_loop())
    
    async def _health_check_loop(self) -> None:
        """Continuous health checking and reconnection loop."""
        while not self._shutdown:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval)
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(self.health_check_interval)
    
    async def _perform_health_checks(self) -> None:
        """Perform health checks on all servers."""
        for server_name, server in self.servers.items():
            if server.disabled:
                continue
            
            if server.status == MCPServerStatus.ERROR:
                # Attempt reconnection if enough time has passed
                if (server.connection_attempts < self.max_connection_attempts and
                    (not server.last_connected or 
                     datetime.now() - server.last_connected > timedelta(seconds=self.reconnect_delay))):
                    
                    logger.info(f"Attempting to reconnect to server: {server_name}")
                    await self.connect_server(server_name)
            
            elif server.status == MCPServerStatus.CONNECTED:
                # Perform basic health check (ping)
                if not await self._ping_server(server_name):
                    logger.warning(f"Health check failed for server: {server_name}")
                    server.status = MCPServerStatus.ERROR
                    server.last_error = "Health check failed"
    
    async def _ping_server(self, server_name: str) -> bool:
        """Ping a server to check if it's responsive."""
        # In a real implementation, this would send a ping request to the MCP server
        # For now, we'll simulate a successful ping
        return True
    
    def get_available_tools(self) -> Dict[str, MCPTool]:
        """Get all available tools from connected servers."""
        return self.available_tools.copy()
    
    def register_builtin_tools(self, tools: List[Dict[str, Any]]) -> None:
        """Register built-in tools in the tool registry."""
        for tool in tools:
            self.tool_registry.register_builtin_tool(tool)
        logger.info(f"Registered {len(tools)} built-in tools")
    
    def get_all_tools_for_llm(self) -> List[Dict[str, Any]]:
        """Get all tools (MCP and built-in) in OpenAI format for LLM."""
        return self.tool_registry.get_tools_for_llm()
    
    def validate_tool_call(self, tool_name: str, parameters: Dict[str, Any]) -> bool:
        """Validate a tool call before execution."""
        validation_result = self.tool_registry.validate_tool_parameters(tool_name, parameters)
        if not validation_result.valid:
            logger.warning(f"Tool validation failed for {tool_name}: {validation_result.errors}")
        return validation_result.valid
    
    def get_server_status(self, server_name: str) -> Optional[MCPServerStatus]:
        """Get the status of a specific server."""
        if server_name in self.servers:
            return self.servers[server_name].status
        return None
    
    def get_all_server_status(self) -> Dict[str, MCPServerStatus]:
        """Get status of all servers."""
        return {name: server.status for name, server in self.servers.items()}
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> MCPToolResult:
        """Execute a tool through the appropriate MCP server."""
        if tool_name not in self.available_tools:
            return MCPToolResult(
                success=False,
                error=f"Tool not found: {tool_name}",
                tool_name=tool_name
            )
        
        tool = self.available_tools[tool_name]
        server = self.servers[tool.server_name]
        
        if not server.is_available():
            return MCPToolResult(
                success=False,
                error=f"Server {tool.server_name} is not available",
                server_name=tool.server_name,
                tool_name=tool_name
            )
        
        start_time = time.time()
        
        try:
            # In a real implementation, this would send the tool execution request
            # to the MCP server and wait for the response
            
            # For now, we'll simulate tool execution
            await asyncio.sleep(0.1)  # Simulate execution time
            
            # Simulate different results based on tool type
            if tool_name == "read_file":
                result = f"File content for: {parameters.get('path', 'unknown')}"
            elif tool_name == "list_directory":
                result = ["file1.txt", "file2.py", "directory/"]
            elif tool_name == "search":
                result = [{"title": "Search Result", "url": "https://example.com"}]
            elif tool_name == "execute_python":
                result = {"output": "Python execution result", "success": True}
            else:
                result = f"Executed {tool_name} with parameters: {parameters}"
            
            execution_time = time.time() - start_time
            
            return MCPToolResult(
                success=True,
                result=result,
                execution_time=execution_time,
                server_name=tool.server_name,
                tool_name=tool_name
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Error executing tool {tool_name}: {e}")
            
            return MCPToolResult(
                success=False,
                error=str(e),
                execution_time=execution_time,
                server_name=tool.server_name,
                tool_name=tool_name
            )
    
    async def shutdown(self) -> None:
        """Shutdown the MCP manager and disconnect all servers."""
        logger.info("Shutting down MCP Server Manager")
        self._shutdown = True
        
        # Cancel health check task
        if self._health_check_task and not self._health_check_task.done():
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
        
        # Disconnect all servers
        disconnect_tasks = []
        for server_name in self.servers:
            task = asyncio.create_task(self.disconnect_server(server_name))
            disconnect_tasks.append(task)
        
        if disconnect_tasks:
            await asyncio.gather(*disconnect_tasks, return_exceptions=True)
        
        # Cancel connection tasks
        for task in self._connection_tasks.values():
            if not task.done():
                task.cancel()
        
        logger.info("MCP Server Manager shutdown complete")