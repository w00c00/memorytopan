"""Agent adapter base interface and utilities"""

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import json
from uuid import UUID
from loguru import logger

from memory_sync.models import Memory, MemoryMetadata, AgentInfo


class AgentAdapter(ABC):
    """Abstract base class for agent adapters"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.agent_id = config.get('id', config.get('name', 'unknown'))
        self.name = config.get('name', 'unknown')
        self.agent_type = config.get('type', 'unknown')
        self.enabled = config.get('enabled', True)
        self._connected = False

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the agent"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Disconnect from the agent"""
        pass

    @abstractmethod
    def read_memories(self) -> List[Memory]:
        """Read all memories from the agent"""
        pass

    @abstractmethod
    def write_memory(self, memory: Memory) -> bool:
        """Write a memory to the agent"""
        pass

    @abstractmethod
    def delete_memory(self, memory_id: UUID) -> bool:
        """Delete a memory from the agent"""
        pass

    @abstractmethod
    def get_info(self) -> AgentInfo:
        """Get agent information"""
        pass

    def is_connected(self) -> bool:
        """Check if connected to agent"""
        return self._connected

    def health_check(self) -> Dict[str, Any]:
        """Check agent health"""
        info = self.get_info()
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "type": self.agent_type,
            "enabled": self.enabled,
            "connected": self._connected,
            "memory_count": info.memory_count
        }


class LocalAgentAdapter(AgentAdapter):
    """Adapter for agents using local file storage"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.memory_path = Path(config.get('memory_path', '~/.memory/memories'))
        self.index_file = config.get('index_file', 'index.json')
        self.watch_changes = config.get('watch_changes', False)

    def connect(self) -> bool:
        """Connect to local agent storage"""
        try:
            self.memory_path = self.memory_path.expanduser()
            self.memory_path.mkdir(parents=True, exist_ok=True)
            self._connected = True
            logger.info(f"Connected to local agent: {self.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to local agent: {e}")
            return False

    def disconnect(self) -> None:
        """Disconnect from local agent"""
        self._connected = False

    def _get_memory_file(self, memory_id: UUID) -> Path:
        """Get memory file path"""
        return self.memory_path / f"{memory_id}.json"

    def read_memories(self) -> List[Memory]:
        """Read all memories from local storage"""
        memories = []

        if not self.memory_path.exists():
            return memories

        for memory_file in self.memory_path.glob("*.json"):
            try:
                with open(memory_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                if 'memory_id' in data:
                    data['memory_id'] = UUID(data['memory_id'])
                if 'parent_id' in data and data['parent_id']:
                    data['parent_id'] = UUID(data['parent_id'])
                if 'conflict_with' in data and data['conflict_with']:
                    data['conflict_with'] = UUID(data['conflict_with'])

                memories.append(Memory(**data))
            except Exception as e:
                logger.warning(f"Failed to load memory from {memory_file}: {e}")

        return memories

    def write_memory(self, memory: Memory) -> bool:
        """Write a memory to local storage"""
        try:
            memory_file = self._get_memory_file(memory.memory_id)
            with open(memory_file, 'w', encoding='utf-8') as f:
                json.dump(memory.model_dump(mode='json'), f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logger.error(f"Failed to write memory: {e}")
            return False

    def delete_memory(self, memory_id: UUID) -> bool:
        """Delete a memory from local storage"""
        try:
            memory_file = self._get_memory_file(memory_id)
            if memory_file.exists():
                memory_file.unlink()
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete memory: {e}")
            return False

    def get_info(self) -> AgentInfo:
        """Get agent information"""
        memories = self.read_memories()
        return AgentInfo(
            agent_id=self.agent_id,
            name=self.name,
            agent_type=self.agent_type,
            enabled=self.enabled,
            memory_path=str(self.memory_path),
            last_seen=datetime.utcnow(),
            memory_count=len(memories),
            capabilities=["read", "write", "delete"]
        )


class JSONFileAgentAdapter(LocalAgentAdapter):
    """Adapter for agents using JSON file format"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.data_file = Path(config.get('data_file', 'memories.json'))

    def read_memories(self) -> List[Memory]:
        """Read memories from JSON file"""
        if not self.data_file.exists():
            return []

        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            memories = []
            for item in data if isinstance(data, list) else data.get('memories', []):
                if 'memory_id' in item:
                    item['memory_id'] = UUID(item['memory_id'])
                if 'parent_id' in item and item['parent_id']:
                    item['parent_id'] = UUID(item['parent_id'])
                if 'conflict_with' in item and item['conflict_with']:
                    item['conflict_with'] = UUID(item['conflict_with'])
                memories.append(Memory(**item))

            return memories
        except Exception as e:
            logger.error(f"Failed to read memories from JSON: {e}")
            return []

    def write_memory(self, memory: Memory) -> bool:
        """Write memories to JSON file"""
        memories = self.read_memories()

        for i, existing in enumerate(memories):
            if existing.memory_id == memory.memory_id:
                memories[i] = memory
                break
        else:
            memories.append(memory)

        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(
                    [m.model_dump(mode='json') for m in memories],
                    f,
                    ensure_ascii=False,
                    indent=2
                )
            return True
        except Exception as e:
            logger.error(f"Failed to write memories to JSON: {e}")
            return False

    def delete_memory(self, memory_id: UUID) -> bool:
        """Delete a memory from JSON file"""
        memories = [m for m in self.read_memories() if m.memory_id != memory_id]
        memories_data = [m.model_dump(mode='json') for m in memories]

        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(memories_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logger.error(f"Failed to delete memory from JSON: {e}")
            return False
