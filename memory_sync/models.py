"""Data models for memory synchronization system"""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import uuid4, UUID
from pydantic import BaseModel, Field, field_validator


class SyncStatus(str, Enum):
    """Memory synchronization status"""
    PENDING = "pending"
    SYNCING = "syncing"
    SYNCED = "synced"
    CONFLICT = "conflict"
    ERROR = "error"
    LOCAL_ONLY = "local_only"
    REMOTE_ONLY = "remote_only"


class SyncMode(str, Enum):
    """Synchronization mode"""
    BIDIRECTIONAL = "bidirectional"
    PULL = "pull"
    PUSH = "push"


class ConflictStrategy(str, Enum):
    """Conflict resolution strategy"""
    NEWEST_WINS = "newest_wins"
    KEEP_BOTH = "keep_both"
    MANUAL = "manual"
    SOURCE_WINS = "source_wins"


class MemoryMetadata(BaseModel):
    """Metadata for a memory entry"""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    tags: List[str] = Field(default_factory=list)
    category: Optional[str] = None
    importance: int = Field(default=5, ge=1, le=10)
    source_agent: Optional[str] = None
    custom: Dict[str, Any] = Field(default_factory=dict)


class Memory(BaseModel):
    """Core memory data model"""
    memory_id: UUID = Field(default_factory=uuid4)
    agent_id: str
    content: str
    metadata: MemoryMetadata = Field(default_factory=MemoryMetadata)
    version: int = Field(default=1, ge=1)
    checksum: Optional[str] = None
    sync_status: SyncStatus = Field(default=SyncStatus.PENDING)
    parent_id: Optional[UUID] = None
    conflict_with: Optional[UUID] = None

    def update_content(self, new_content: str) -> None:
        """Update memory content and increment version"""
        self.content = new_content
        self.version += 1
        self.metadata.updated_at = datetime.utcnow()
        self.sync_status = SyncStatus.PENDING

    def mark_synced(self) -> None:
        """Mark memory as synced"""
        self.sync_status = SyncStatus.SYNCED

    def mark_conflict(self, conflict_id: UUID) -> None:
        """Mark memory as having conflict"""
        self.sync_status = SyncStatus.CONFLICT
        self.conflict_with = conflict_id


class Checkpoint(BaseModel):
    """Time checkpoint for memory snapshots"""
    checkpoint_id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    label: str
    description: Optional[str] = None
    memory_ids: List[UUID] = Field(default_factory=list)
    parent_checkpoint: Optional[UUID] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def add_memory(self, memory_id: UUID) -> None:
        """Add memory to checkpoint"""
        if memory_id not in self.memory_ids:
            self.memory_ids.append(memory_id)

    def remove_memory(self, memory_id: UUID) -> None:
        """Remove memory from checkpoint"""
        if memory_id in self.memory_ids:
            self.memory_ids.remove(memory_id)


class SyncState(BaseModel):
    """State of synchronization between two nodes"""
    state_id: UUID = Field(default_factory=uuid4)
    source_id: str
    target_id: str
    last_sync: Optional[datetime] = None
    sync_mode: SyncMode = Field(default=SyncMode.BIDIRECTIONAL)
    pending_changes: List[UUID] = Field(default_factory=list)
    conflict_count: int = Field(default=0)
    total_synced: int = Field(default=0)


class AgentInfo(BaseModel):
    """Information about a connected agent"""
    agent_id: str
    name: str
    agent_type: str
    enabled: bool = True
    memory_path: Optional[str] = None
    last_seen: Optional[datetime] = None
    memory_count: int = 0
    capabilities: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SyncResult(BaseModel):
    """Result of a sync operation"""
    success: bool
    synced_count: int = 0
    conflict_count: int = 0
    error_count: int = 0
    skipped_count: int = 0
    errors: List[str] = Field(default_factory=list)
    duration_seconds: float = 0.0
    details: Dict[str, Any] = Field(default_factory=dict)


class MemoryIndex(BaseModel):
    """Index of memories for quick lookup"""
    index_id: UUID = Field(default_factory=uuid4)
    agent_id: str
    memories: Dict[str, Memory] = Field(default_factory=dict)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    version: int = Field(default=1)

    def add_memory(self, memory: Memory) -> None:
        """Add memory to index"""
        self.memories[str(memory.memory_id)] = memory
        self.last_updated = datetime.utcnow()
        self.version += 1

    def remove_memory(self, memory_id: UUID) -> None:
        """Remove memory from index"""
        if str(memory_id) in self.memories:
            del self.memories[str(memory_id)]
            self.last_updated = datetime.utcnow()
            self.version += 1

    def get_memory(self, memory_id: UUID) -> Optional[Memory]:
        """Get memory by ID"""
        return self.memories.get(str(memory_id))

    def list_memories(self, tags: Optional[List[str]] = None) -> List[Memory]:
        """List memories, optionally filtered by tags"""
        memories = list(self.memories.values())
        if tags:
            memories = [
                m for m in memories
                if any(tag in m.metadata.tags for tag in tags)
            ]
        return memories
