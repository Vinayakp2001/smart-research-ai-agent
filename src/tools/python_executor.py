"""Secure Python code execution tool using Jupyter kernel."""

import json
import sys
import traceback
from typing import Dict, Any, Optional
from jupyter_client import KernelManager
import io
import contextlib

class PythonExecutor:
    """Secure Python code executor using Jupyter kernel."""
    
    def __init__(self):
        self.km = None
        self.kc = None
        self._setup_kernel()
    
    def _setup_kernel(self):
        """Initialize the Jupyter kernel."""
        try:
            self.km = KernelManager()
            self.km.start_kernel()
            self.kc = self.km.client()
            self.kc.start_channels()
            # Wait for kernel to be ready
            self.kc.wait_for_ready(timeout=30)
        except Exception as e:
            raise Exception(f"Failed to start Python kernel: {str(e)}")
    
    def execute_code(self, code: str, timeout: int = 30) -> Dict[str, Any]:
        """Execute Python code and return results."""
        if not self.kc:
            raise Exception("Python kernel not initialized")
        
        try:
            # Execute the code
            msg_id = self.kc.execute(code)
            
            # Collect outputs
            outputs = []
            stdout_content = []
            stderr_content = []
            
            # Wait for execution to complete
            while True:
                try:
                    msg = self.kc.get_iopub_msg(timeout=timeout)
                    if msg['msg_type'] == 'status' and msg['content']['execution_state'] == 'idle':
                        break
                    elif msg['msg_type'] == 'execute_result':
                        outputs.append({
                            'type': 'result',
                            'data': msg['content']['data'],
                            'execution_count': msg['content']['execution_count']
                        })
                    elif msg['msg_type'] == 'stream':
                        if msg['content']['name'] == 'stdout':
                            stdout_content.append(msg['content']['text'])
                        elif msg['content']['name'] == 'stderr':
                            stderr_content.append(msg['content']['text'])
                    elif msg['msg_type'] == 'error':
                        stderr_content.append('\n'.join(msg['content']['traceback']))
                except:
                    break
            
            # Get the final result
            stdout = ''.join(stdout_content)
            stderr = ''.join(stderr_content)
            
            return {
                'success': len(stderr) == 0,
                'stdout': stdout,
                'stderr': stderr,
                'outputs': outputs,
                'result': outputs[-1]['data'] if outputs else None
            }
            
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': str(e),
                'outputs': [],
                'result': None
            }
    
    def cleanup(self):
        """Clean up the kernel."""
        if self.kc:
            self.kc.stop_channels()
        if self.km:
            self.km.shutdown_kernel()

# Global executor instance
_executor = None

def execute_python_code(code: str, timeout: int = 30) -> Dict[str, Any]:
    """Execute Python code using the global executor."""
    global _executor
    if _executor is None:
        _executor = PythonExecutor()
    
    return _executor.execute_code(code, timeout)

def cleanup_python_executor():
    """Clean up the global executor."""
    global _executor
    if _executor:
        _executor.cleanup()
        _executor = None


