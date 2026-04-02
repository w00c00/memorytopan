"""Memory storage engine - Core storage and retrieval operations"""

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Set
from uuid import UUID
import shutil
from loguru import logger

from memory_sync.models import (
    Memory, MemoryMetadata, MemoryIndex, Checkpoint,
    SyncStatus
)


class MemoryStore:
    """Core memory storage engine with indexing and retrieval"""

    def __init__(self, base_path: Path):
        self.base_path = Path(base_path)
        self.memories_path = self.base_path / "memories"
        self.indexes_path = self.base_path / "indexes"
        self.checkpoints_path = self.base_path / "checkpoints"
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Ensure storage directories exist"""
        for path in [self.memories_path, self.indexes_path, self.checkpoints_path]:
            path.mkdir(parents=True, exist_ok=True)

    def _get_memory_file(self, memory_id: UUID) -> Path:
        """Get file path for a memory"""
        return self.memories_path / f"{memory_id}.json"

    def _calculate_checksum(self, content: str) -> str:
        """Calculate SHA256 checksum of content"""
        return hashlib.sha256(content.encode()).hexdigest()

    def save_memory(self, memory: Memory) -> bool:
        """Save a memory to storage"""
        try:
            memory.checksum = self._calculate_checksum(memory.content)
            memory.metadata.updated_at = datetime.utcnow()

            memory_file = self._get_memory_file(memory.memory_id)
            with open(memory_file, 'w', encoding='utf-8') as f:
                json.dump(memory.model_dump(mode='json'), f, ensure_ascii=False, indent=2)

            logger.debug(f"Saved memory {memory.memory_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to save memory {memory.memory_id}: {e}")
            return False

    def load_memory(self, memory_id: UUID) -> Optional[Memory]:
        """Load a memory from storage"""
        try:
            memory_file = self._get_memory_file(memory_id)
            if not memory_file.exists():
                return None

            with open(memory_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            data['memory_id'] = UUID(data['memory_id'])
            data['parent_id'] = UUID(data['parent_id']) if data.get('parent_id') else None
            data['conflict_with'] = UUID(data['conflict_with']) if data.get('conflict_with') else None

            return Memory(**data)
        except Exception as e:
            logger.error(f"Failed to load memory {memory_id}: {e}")
            return None

    def delete_memory(self, memory_id: UUID) -> bool:
        """Delete a memory from storage"""
        try:
            memory_file = self._get_memory_file(memory_id)
            if memory_file.exists():
                memory_file.unlink()
                logger.debug(f"Deleted memory {memory_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete memory {memory_id}: {e}")
            return False

    def list_memories(self, agent_id: Optional[str] = None,
                     tags: Optional[List[str]] = None,
                     since: Optional[datetime] = None) -> List[Memory]:
        """List memories with optional filters"""
        memories = []

        for memory_file in self.memories_path.glob("*.json"):
            try:
                with open(memory_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                data['memory_id'] = UUID(data['memory_id'])
                data['parent_id'] = UUID(data['parent_id']) if data.get('parent_id') else None
                data['conflict_with'] = UUID(data['conflict_with']) if data.get('conflict_with') else None

                memory = Memory(**data)

                if agent_id and memory.agent_id != agent_id:
                    continue

                if tags and not any(tag in memory.metadata.tags for tag in tags):
                    continue

                if since and memory.metadata.updated_at < since:
                    continue

                memories.append(memory)
            except Exception as e:
                logger.warning(f"Failed to load memory from {memory_file}: {e}")
                continue

        return sorted(memories, key=lambda m: m.metadata.updated_at, reverse=True)

    def create_index(self, agent_id: str) -> MemoryIndex:
        """Create or update index for an agent"""
        memories = self.list_memories(agent_id=agent_id)
        index = MemoryIndex(agent_id=agent_id)

        for memory in memories:
            index.add_memory(memory)

        index_file = self.indexes_path / f"{agent_id}.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index.model_dump(mode='json'), f, ensure_ascii=False, indent=2)

        return index

    def load_index(self, agent_id: str) -> Optional[MemoryIndex]:
        """Load index for an agent"""
        index_file = self.indexes_path / f"{agent_id}.json"
        if not index_file.exists():
            return None

        try:
            with open(index_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            data['index_id'] = UUID(data['index_id'])
            return MemoryIndex(**data)
        except Exception as e:
            logger.error(f"Failed to load index for {agent_id}: {e}")
            return None

    def create_checkpoint(self, label: str, description: Optional[str] = None,
                         agent_id: Optional[str] = None,
                         memory_ids: Optional[List[UUID]] = None) -> Checkpoint:
        """Create a time checkpoint"""
        if memory_ids is None:
            memories = self.list_memories(agent_id=agent_id)
            memory_ids = [m.memory_id for m in memories]

        checkpoint = Checkpoint(
            label=label,
            description=description,
            memory_ids=memory_ids
        )

        checkpoint_file = self.checkpoints_path / f"{checkpoint.checkpoint_id}.json"
        with open(checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(checkpoint.model_dump(mode='json'), f, ensure_ascii=False, indent=2)

        logger.info(f"Created checkpoint {checkpoint.checkpoint_id}: {label}")
        return checkpoint

    def load_checkpoint(self, checkpoint_id: UUID) -> Optional[Checkpoint]:
        """Load a checkpoint"""
        checkpoint_file = self.checkpoints_path / f"{checkpoint_id}.json"
        if not checkpoint_file.exists():
            return None

        try:
            with open(checkpoint_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            data['checkpoint_id'] = UUID(data['checkpoint_id'])
            data['parent_checkpoint'] = UUID(data['parent_checkpoint']) if data.get('parent_checkpoint') else None
            data['memory_ids'] = [UUID(mid) for mid in data['memory_ids']]

            return Checkpoint(**data)
        except Exception as e:
            logger.error(f"Failed to load checkpoint {checkpoint_id}: {e}")
            return None

    def list_checkpoints(self) -> List[Checkpoint]:
        """List all checkpoints"""
        checkpoints = []

        for checkpoint_file in self.checkpoints_path.glob("*.json"):
            try:
                with open(checkpoint_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                data['checkpoint_id'] = UUID(data['checkpoint_id'])
                data['parent_checkpoint'] = UUID(data['parent_checkpoint']) if data.get('parent_checkpoint') else None
                data['memory_ids'] = [UUID(mid) for mid in data['memory_ids']]

                checkpoints.append(Checkpoint(**data))
            except Exception as e:
                logger.warning(f"Failed to load checkpoint from {checkpoint_file}: {e}")

        return sorted(checkpoints, key=lambda c: c.timestamp, reverse=True)

    def restore_checkpoint(self, checkpoint_id: UUID,
                          target_agent_id: str,
                          create_backup: bool = True) -> List[Memory]:
        """Restore memories from a checkpoint"""
        checkpoint = self.load_checkpoint(checkpoint_id)
        if not checkpoint:
            raise ValueError(f"Checkpoint {checkpoint_id} not found")

        restored_memories = []

        if create_backup:
            backup_label = f"pre_restore_{checkpoint.label}_{datetime.utcnow().isoformat()}"
            self.create_checkpoint(backup_label, f"Backup before restoring checkpoint {checkpoint_id}")

        for memory_id in checkpoint.memory_ids:
            memory = self.load_memory(memory_id)
            if memory:
                memory.agent_id = target_agent_id
                memory.sync_status = SyncStatus.PENDING
                self.save_memory(memory)
                restored_memories.append(memory)

        logger.info(f"Restored {len(restored_memories)} memories from checkpoint {checkpoint_id}")
        return restored_memories

    def get_memories_by_ids(self, memory_ids: List[UUID]) -> List[Memory]:
        """Load multiple memories by IDs"""
        memories = []
        for memory_id in memory_ids:
            memory = self.load_memory(memory_id)
            if memory:
                memories.append(memory)
        return memories

    def get_memory_count(self, agent_id: Optional[str] = None) -> int:
        """Get count of memories"""
        return len(self.list_memories(agent_id=agent_id))

    def find_conflicts(self, memory_id: UUID) -> List[Memory]:
        """Find memories that conflict with given memory"""
        memory = self.load_memory(memory_id)
        if not memory:
            return []

        conflicts = []
        all_memories = self.list_memories()

        for other in all_memories:
            if other.memory_id == memory_id:
                continue
            if other.agent_id == memory.agent_id and other.checksum == memory.checksum:
                continue
            if other.metadata.updated_at == memory.metadata.updated_at:
                if other.content != memory.content:
                    conflicts.append(other)

        return conflicts
