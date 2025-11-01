"""Enhanced conversation management for OpenAI Agents integration."""

import json
import logging
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import uuid

logger = logging.getLogger(__name__)


class ConversationPriority(Enum):
    """Priority levels for conversation management."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


class MessageType(Enum):
    """Types of messages in conversation."""
    USER_INPUT = "user_input"
    AGENT_RESPONSE = "agent_response"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    SYSTEM_MESSAGE = "system_message"
    ERROR_MESSAGE = "error_message"


@dataclass
class ConversationMessage:
    """Enhanced message structure for conversation management."""
    id: str
    timestamp: datetime
    message_type: MessageType
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Message relationships
    parent_id: Optional[str] = None
    thread_id: Optional[str] = None
    
    # Processing information
    processing_time: Optional[float] = None
    tokens_used: Optional[int] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "message_type": self.message_type.value,
            "content": self.content,
            "metadata": self.metadata,
            "parent_id": self.parent_id,
            "thread_id": self.thread_id,
            "processing_time": self.processing_time,
            "tokens_used": self.tokens_used
        }


@dataclass
class ConversationThread:
    """Represents a conversation thread with multiple messages."""
    id: str
    name: str
    created_at: datetime
    last_activity: datetime
    messages: List[ConversationMessage] = field(default_factory=list)
    priority: ConversationPriority = ConversationPriority.NORMAL
    
    # Thread metadata
    tags: List[str] = field(default_factory=list)
    summary: Optional[str] = None
    total_tokens: int = 0
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
    
    def add_message(self, message: ConversationMessage) -> None:
        """Add a message to the thread."""
        message.thread_id = self.id
        self.messages.append(message)
        self.last_activity = datetime.now()
        
        # Update token count
        if message.tokens_used:
            self.total_tokens += message.tokens_used
    
    def get_recent_messages(self, count: int = 10) -> List[ConversationMessage]:
        """Get the most recent messages."""
        return self.messages[-count:] if self.messages else []
    
    def get_messages_by_type(self, message_type: MessageType) -> List[ConversationMessage]:
        """Get messages of a specific type."""
        return [msg for msg in self.messages if msg.message_type == message_type]
    
    def get_conversation_duration(self) -> timedelta:
        """Get the duration of the conversation."""
        if not self.messages:
            return timedelta(0)
        
        first_message = min(self.messages, key=lambda m: m.timestamp)
        last_message = max(self.messages, key=lambda m: m.timestamp)
        
        return last_message.timestamp - first_message.timestamp
    
    def generate_summary(self, max_length: int = 200) -> str:
        """Generate a summary of the conversation thread."""
        if not self.messages:
            return "Empty conversation"
        
        user_messages = self.get_messages_by_type(MessageType.USER_INPUT)
        agent_messages = self.get_messages_by_type(MessageType.AGENT_RESPONSE)
        
        summary_parts = []
        
        if user_messages:
            first_user_msg = user_messages[0].content[:100]
            summary_parts.append(f"Started with: {first_user_msg}")
        
        if agent_messages:
            summary_parts.append(f"Agent responses: {len(agent_messages)}")
        
        tool_calls = len(self.get_messages_by_type(MessageType.TOOL_CALL))
        if tool_calls > 0:
            summary_parts.append(f"Tool calls: {tool_calls}")
        
        summary = " | ".join(summary_parts)
        
        if len(summary) > max_length:
            summary = summary[:max_length-3] + "..."
        
        return summary


class EnhancedConversationManager:
    """Enhanced conversation manager with multi-thread support and optimization."""
    
    def __init__(self, max_threads: int = 100, max_messages_per_thread: int = 1000):
        self.max_threads = max_threads
        self.max_messages_per_thread = max_messages_per_thread
        
        # Storage
        self.threads: Dict[str, ConversationThread] = {}
        self.active_thread_id: Optional[str] = None
        
        # Performance tracking
        self.stats = {
            "total_messages": 0,
            "total_threads": 0,
            "total_tokens": 0,
            "average_response_time": 0.0,
            "message_types": {msg_type.value: 0 for msg_type in MessageType}
        }
        
        # Memory management
        self.memory_optimization_enabled = True
        self.auto_summarize_threshold = 50  # Messages before auto-summarization
    
    def create_thread(self, name: str, priority: ConversationPriority = ConversationPriority.NORMAL) -> str:
        """Create a new conversation thread."""
        
        thread = ConversationThread(
            id=str(uuid.uuid4()),
            name=name,
            created_at=datetime.now(),
            last_activity=datetime.now(),
            priority=priority
        )
        
        # Manage thread limit
        if len(self.threads) >= self.max_threads:
            self._cleanup_old_threads()
        
        self.threads[thread.id] = thread
        self.active_thread_id = thread.id
        self.stats["total_threads"] += 1
        
        logger.info(f"Created conversation thread: {name} ({thread.id})")
        return thread.id
    
    def set_active_thread(self, thread_id: str) -> bool:
        """Set the active conversation thread."""
        if thread_id in self.threads:
            self.active_thread_id = thread_id
            return True
        return False
    
    def add_message(
        self,
        content: str,
        message_type: MessageType,
        thread_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        parent_id: Optional[str] = None,
        processing_time: Optional[float] = None,
        tokens_used: Optional[int] = None
    ) -> str:
        """Add a message to a conversation thread."""
        
        # Use active thread if none specified
        if thread_id is None:
            thread_id = self.active_thread_id
        
        if thread_id is None or thread_id not in self.threads:
            # Create a default thread
            thread_id = self.create_thread("Default Conversation")
        
        thread = self.threads[thread_id]
        
        # Create message
        message = ConversationMessage(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            message_type=message_type,
            content=content,
            metadata=metadata or {},
            parent_id=parent_id,
            processing_time=processing_time,
            tokens_used=tokens_used
        )
        
        # Add to thread
        thread.add_message(message)
        
        # Update statistics
        self.stats["total_messages"] += 1
        self.stats["message_types"][message_type.value] += 1
        
        if tokens_used:
            self.stats["total_tokens"] += tokens_used
        
        if processing_time:
            self._update_average_response_time(processing_time)
        
        # Check if thread needs optimization
        if (self.memory_optimization_enabled and 
            len(thread.messages) > self.auto_summarize_threshold):
            self._optimize_thread_memory(thread_id)
        
        logger.debug(f"Added {message_type.value} message to thread {thread_id}")
        return message.id
    
    def get_conversation_history(
        self,
        thread_id: Optional[str] = None,
        max_messages: Optional[int] = None,
        include_metadata: bool = False
    ) -> List[Dict[str, Any]]:
        """Get conversation history for a thread."""
        
        if thread_id is None:
            thread_id = self.active_thread_id
        
        if thread_id is None or thread_id not in self.threads:
            return []
        
        thread = self.threads[thread_id]
        messages = thread.get_recent_messages(max_messages) if max_messages else thread.messages
        
        history = []
        for message in messages:
            msg_dict = {
                "id": message.id,
                "timestamp": message.timestamp.isoformat(),
                "type": message.message_type.value,
                "content": message.content
            }
            
            if include_metadata:
                msg_dict.update({
                    "metadata": message.metadata,
                    "parent_id": message.parent_id,
                    "processing_time": message.processing_time,
                    "tokens_used": message.tokens_used
                })
            
            history.append(msg_dict)
        
        return history
    
    def search_messages(
        self,
        query: str,
        thread_id: Optional[str] = None,
        message_type: Optional[MessageType] = None
    ) -> List[ConversationMessage]:
        """Search for messages containing specific text."""
        
        results = []
        threads_to_search = [self.threads[thread_id]] if thread_id else self.threads.values()
        
        for thread in threads_to_search:
            for message in thread.messages:
                # Filter by message type if specified
                if message_type and message.message_type != message_type:
                    continue
                
                # Search in content
                if query.lower() in message.content.lower():
                    results.append(message)
        
        return results
    
    def get_thread_summary(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Get a summary of a conversation thread."""
        
        if thread_id not in self.threads:
            return None
        
        thread = self.threads[thread_id]
        
        return {
            "id": thread.id,
            "name": thread.name,
            "created_at": thread.created_at.isoformat(),
            "last_activity": thread.last_activity.isoformat(),
            "message_count": len(thread.messages),
            "duration": str(thread.get_conversation_duration()),
            "total_tokens": thread.total_tokens,
            "priority": thread.priority.value,
            "tags": thread.tags,
            "summary": thread.generate_summary()
        }
    
    def get_all_threads_summary(self) -> List[Dict[str, Any]]:
        """Get summaries of all conversation threads."""
        
        summaries = []
        for thread_id in self.threads:
            summary = self.get_thread_summary(thread_id)
            if summary:
                summaries.append(summary)
        
        # Sort by last activity (most recent first)
        summaries.sort(key=lambda x: x["last_activity"], reverse=True)
        
        return summaries
    
    def _cleanup_old_threads(self) -> None:
        """Clean up old threads to manage memory."""
        
        # Sort threads by last activity
        sorted_threads = sorted(
            self.threads.items(),
            key=lambda x: x[1].last_activity
        )
        
        # Remove oldest threads (keep 80% of max)
        threads_to_remove = len(sorted_threads) - int(self.max_threads * 0.8)
        
        for i in range(threads_to_remove):
            thread_id, thread = sorted_threads[i]
            
            # Don't remove active thread
            if thread_id != self.active_thread_id:
                logger.info(f"Cleaning up old thread: {thread.name} ({thread_id})")
                del self.threads[thread_id]
    
    def _optimize_thread_memory(self, thread_id: str) -> None:
        """Optimize memory usage for a thread by summarizing old messages."""
        
        if thread_id not in self.threads:
            return
        
        thread = self.threads[thread_id]
        
        if len(thread.messages) <= self.auto_summarize_threshold:
            return
        
        # Keep recent messages, summarize older ones
        recent_count = self.auto_summarize_threshold // 2
        recent_messages = thread.messages[-recent_count:]
        old_messages = thread.messages[:-recent_count]
        
        # Create summary of old messages
        if old_messages:
            summary_content = f"[Summarized {len(old_messages)} earlier messages from {old_messages[0].timestamp.strftime('%Y-%m-%d %H:%M')} to {old_messages[-1].timestamp.strftime('%Y-%m-%d %H:%M')}]"
            
            summary_message = ConversationMessage(
                id=str(uuid.uuid4()),
                timestamp=old_messages[-1].timestamp,
                message_type=MessageType.SYSTEM_MESSAGE,
                content=summary_content,
                metadata={"summarized_count": len(old_messages)}
            )
            
            # Replace old messages with summary + recent messages
            thread.messages = [summary_message] + recent_messages
            
            logger.info(f"Optimized thread {thread_id}: summarized {len(old_messages)} messages")
    
    def _update_average_response_time(self, response_time: float) -> None:
        """Update average response time statistics."""
        
        current_avg = self.stats["average_response_time"]
        total_messages = self.stats["total_messages"]
        
        if total_messages == 1:
            self.stats["average_response_time"] = response_time
        else:
            # Calculate running average
            self.stats["average_response_time"] = (
                (current_avg * (total_messages - 1) + response_time) / total_messages
            )
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get conversation management statistics."""
        
        active_threads = len([t for t in self.threads.values() 
                            if (datetime.now() - t.last_activity).days < 1])
        
        return {
            **self.stats,
            "active_threads": len(self.threads),
            "active_threads_24h": active_threads,
            "memory_optimization_enabled": self.memory_optimization_enabled,
            "auto_summarize_threshold": self.auto_summarize_threshold
        }
    
    def export_thread(self, thread_id: str, format: str = "json") -> Optional[str]:
        """Export a conversation thread to various formats."""
        
        if thread_id not in self.threads:
            return None
        
        thread = self.threads[thread_id]
        
        if format == "json":
            export_data = {
                "thread_info": self.get_thread_summary(thread_id),
                "messages": [msg.to_dict() for msg in thread.messages]
            }
            return json.dumps(export_data, indent=2)
        
        elif format == "text":
            lines = [f"Conversation: {thread.name}"]
            lines.append(f"Created: {thread.created_at}")
            lines.append("-" * 50)
            
            for message in thread.messages:
                timestamp = message.timestamp.strftime("%Y-%m-%d %H:%M:%S")
                lines.append(f"[{timestamp}] {message.message_type.value.upper()}: {message.content}")
            
            return "\n".join(lines)
        
        return None
    
    def clear_thread(self, thread_id: str) -> bool:
        """Clear all messages from a thread."""
        
        if thread_id not in self.threads:
            return False
        
        thread = self.threads[thread_id]
        message_count = len(thread.messages)
        thread.messages.clear()
        thread.total_tokens = 0
        
        logger.info(f"Cleared {message_count} messages from thread {thread_id}")
        return True
    
    def delete_thread(self, thread_id: str) -> bool:
        """Delete a conversation thread."""
        
        if thread_id not in self.threads:
            return False
        
        thread_name = self.threads[thread_id].name
        del self.threads[thread_id]
        
        # Update active thread if necessary
        if self.active_thread_id == thread_id:
            self.active_thread_id = None
            if self.threads:
                self.active_thread_id = next(iter(self.threads.keys()))
        
        logger.info(f"Deleted thread: {thread_name} ({thread_id})")
        return True