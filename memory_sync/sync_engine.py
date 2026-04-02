"""Synchronization engine - Core sync logic and conflict resolution"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Set
from uuid import UUID
import time
from loguru import logger

from memory_sync.models import (
    Memory, SyncStatus, SyncMode, ConflictStrategy,
    SyncState, SyncResult, Checkpoint
)
from memory_sync.memory_store import MemoryStore
from memory_sync.storage import StorageAdapter
from memory_sync.config import Config


class Conflict:
    """Represents a sync conflict between memories"""

    def __init__(self, local_memory: Memory, remote_memory: Memory, storage: str):
        self.local_memory = local_memory
        self.remote_memory = remote_memory
        self.storage = storage
        self.timestamp = datetime.utcnow()
        self.resolved = False
        self.resolution: Optional[str] = None

    def auto_resolve(self, strategy: ConflictStrategy) -> Memory:
        """Auto resolve conflict based on strategy"""
        if strategy == ConflictStrategy.NEWEST_WINS:
            if self.local_memory.metadata.updated_at > self.remote_memory.metadata.updated_at:
                return self.local_memory
            else:
                return self.remote_memory
        elif strategy == ConflictStrategy.SOURCE_WINS:
            return self.remote_memory
        else:
            return self.local_memory


class SyncEngine:
    """Core synchronization engine"""

    def __init__(self, config: Config, local_store: MemoryStore):
        self.config = config
        self.local_store = local_store
        self.conflict_strategy = ConflictStrategy(config.sync.conflict_strategy)
        self._sync_states: Dict[str, SyncState] = {}

    def sync(self,
             source_adapter: StorageAdapter,
             target_adapter: Optional[StorageAdapter] = None,
             mode: SyncMode = None,
             agent_id: Optional[str] = None,
             tags: Optional[List[str]] = None,
             checkpoint_id: Optional[UUID] = None) -> SyncResult:
        """Perform synchronization operation"""
        start_time = time.time()

        if mode is None:
            mode = SyncMode(self.config.sync.default_mode)

        logger.info(f"Starting sync: mode={mode.value}, source={source_adapter.name}")

        if not source_adapter.connect():
            return SyncResult(
                success=False,
                errors=[f"Failed to connect to source: {source_adapter.name}"]
            )

        if target_adapter and not target_adapter.connect():
            source_adapter.disconnect()
            return SyncResult(
                success=False,
                errors=[f"Failed to connect to target: {target_adapter.name}"]
            )

        try:
            result = SyncResult(success=True)

            if mode == SyncMode.PULL:
                result = self._pull_sync(source_adapter, agent_id, tags, checkpoint_id)
            elif mode == SyncMode.PUSH:
                result = self._push_sync(source_adapter, agent_id, tags, checkpoint_id)
            elif mode == SyncMode.BIDIRECTIONAL:
                if target_adapter is None:
                    return SyncResult(
                        success=False,
                        errors=["Bidirectional sync requires target adapter"]
                    )
                result = self._bidirectional_sync(
                    source_adapter, target_adapter, agent_id, tags, checkpoint_id
                )

            result.duration_seconds = time.time() - start_time
            logger.info(f"Sync completed: {result.synced_count} synced, "
                        f"{result.conflict_count} conflicts, "
                        f"{result.error_count} errors")
            return result

        finally:
            source_adapter.disconnect()
            if target_adapter:
                target_adapter.disconnect()

    def _pull_sync(self,
                  source: StorageAdapter,
                  agent_id: Optional[str],
                  tags: Optional[List[str]],
                  checkpoint_id: Optional[UUID]) -> SyncResult:
        """Pull memories from remote to local"""
        result = SyncResult(success=True)

        if checkpoint_id:
            checkpoint = self.local_store.load_checkpoint(checkpoint_id)
            if not checkpoint:
                return SyncResult(success=False, errors=[f"Checkpoint not found: {checkpoint_id}"])
            target_ids = set(checkpoint.memory_ids)
        else:
            target_ids = None

        remote_ids = set(source.list_memories())
        local_ids = set(m.memory_id for m in self.local_store.list_memories(agent_id=agent_id))

        to_pull = remote_ids - local_ids if target_ids is None else remote_ids & target_ids

        for memory_id in to_pull:
            try:
                remote_memory = source.read_memory(memory_id)
                if not remote_memory:
                    continue

                if tags and not any(tag in remote_memory.metadata.tags for tag in tags):
                    continue

                if self.config.sync.verify_checksums and remote_memory.checksum:
                    content = remote_memory.content
                    import hashlib
                    calculated = hashlib.sha256(content.encode()).hexdigest()
                    if calculated != remote_memory.checksum:
                        logger.warning(f"Checksum mismatch for {memory_id}, skipping")
                        result.error_count += 1
                        result.errors.append(f"Checksum mismatch: {memory_id}")
                        continue

                remote_memory.sync_status = SyncStatus.SYNCED
                self.local_store.save_memory(remote_memory)
                result.synced_count += 1

            except Exception as e:
                logger.error(f"Failed to pull memory {memory_id}: {e}")
                result.error_count += 1
                result.errors.append(f"Pull failed: {memory_id} - {str(e)}")

        return result

    def _push_sync(self,
                   target: StorageAdapter,
                   agent_id: Optional[str],
                   tags: Optional[List[str]],
                   checkpoint_id: Optional[UUID]) -> SyncResult:
        """Push memories from local to remote"""
        result = SyncResult(success=True)

        if checkpoint_id:
            checkpoint = self.local_store.load_checkpoint(checkpoint_id)
            if not checkpoint:
                return SyncResult(success=False, errors=[f"Checkpoint not found: {checkpoint_id}"])
            target_ids = set(checkpoint.memory_ids)
        else:
            target_ids = None

        local_memories = self.local_store.list_memories(agent_id=agent_id)

        for memory in local_memories:
            if target_ids and memory.memory_id not in target_ids:
                continue

            if tags and not any(tag in memory.metadata.tags for tag in tags):
                continue

            try:
                target.write_memory(memory)
                memory.sync_status = SyncStatus.SYNCED
                self.local_store.save_memory(memory)
                result.synced_count += 1

            except Exception as e:
                logger.error(f"Failed to push memory {memory.memory_id}: {e}")
                result.error_count += 1
                result.errors.append(f"Push failed: {memory.memory_id} - {str(e)}")

        return result

    def _bidirectional_sync(self,
                            source: StorageAdapter,
                            target: StorageAdapter,
                            agent_id: Optional[str],
                            tags: Optional[List[str]],
                            checkpoint_id: Optional[UUID]) -> SyncResult:
        """Perform bidirectional synchronization"""
        result = SyncResult(success=True)

        source_ids = set(source.list_memories())
        target_ids = set(target.list_memories())

        common_ids = source_ids & target_ids
        only_source = source_ids - target_ids
        only_target = target_ids - source_ids

        for memory_id in only_source:
            try:
                memory = source.read_memory(memory_id)
                if memory:
                    target.write_memory(memory)
                    result.synced_count += 1
            except Exception as e:
                result.error_count += 1
                result.errors.append(f"Failed to sync {memory_id}: {str(e)}")

        for memory_id in only_target:
            try:
                memory = target.read_memory(memory_id)
                if memory:
                    source.write_memory(memory)
                    result.synced_count += 1
            except Exception as e:
                result.error_count += 1
                result.errors.append(f"Failed to sync {memory_id}: {str(e)}")

        for memory_id in common_ids:
            conflict = self._detect_conflict(source, target, memory_id)
            if conflict:
                resolution = conflict.auto_resolve(self.conflict_strategy)
                try:
                    source.write_memory(resolution)
                    target.write_memory(resolution)
                    result.conflict_count += 1
                except Exception as e:
                    result.error_count += 1
                    result.errors.append(f"Conflict resolution failed for {memory_id}: {str(e)}")
            else:
                result.skipped_count += 1

        return result

    def _detect_conflict(self,
                        source: StorageAdapter,
                        target: StorageAdapter,
                        memory_id: UUID) -> Optional[Conflict]:
        """Detect conflict between source and target memories"""
        source_memory = source.read_memory(memory_id)
        target_memory = target.read_memory(memory_id)

        if not source_memory or not target_memory:
            return None

        if source_memory.checksum == target_memory.checksum:
            return None

        if source_memory.metadata.updated_at == target_memory.metadata.updated_at:
            return None

        return Conflict(source_memory, target_memory, source.name)

    def resolve_conflict(self,
                         memory_id: UUID,
                         keep_local: bool = True,
                         local_memory: Optional[Memory] = None) -> bool:
        """Manually resolve a conflict"""
        try:
            memory = local_memory or self.local_store.load_memory(memory_id)
            if not memory:
                return False

            memory.sync_status = SyncStatus.SYNCED
            memory.conflict_with = None
            self.local_store.save_memory(memory)

            logger.info(f"Resolved conflict for memory {memory_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to resolve conflict: {e}")
            return False

    def get_sync_status(self, source_name: str, target_name: str) -> Optional[SyncState]:
        """Get current sync state"""
        state_key = f"{source_name}->{target_name}"
        return self._sync_states.get(state_key)

    def update_sync_state(self,
                         source_name: str,
                         target_name: str,
                         synced_count: int = 0,
                         conflict_count: int = 0) -> None:
        """Update sync state"""
        state_key = f"{source_name}->{target_name}"
        self._sync_states[state_key] = SyncState(
            source_id=source_name,
            target_id=target_name,
            last_sync=datetime.utcnow(),
            total_synced=synced_count,
            conflict_count=conflict_count
        )
