"""Storage adapter base interface"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional, Dict, Any
from uuid import UUID
import json

from memory_sync.models import Memory


class StorageAdapter(ABC):
    """Abstract base class for storage adapters"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = config.get('name', 'unknown')
        self.enabled = config.get('enabled', True)
        self.storage_type = config.get('type', 'local')

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the storage"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Disconnect from the storage"""
        pass

    @abstractmethod
    def exists(self, path: str) -> bool:
        """Check if path exists"""
        pass

    @abstractmethod
    def read_file(self, path: str) -> Optional[bytes]:
        """Read file from storage"""
        pass

    @abstractmethod
    def write_file(self, path: str, content: bytes) -> bool:
        """Write file to storage"""
        pass

    @abstractmethod
    def delete_file(self, path: str) -> bool:
        """Delete file from storage"""
        pass

    @abstractmethod
    def list_files(self, path: str = "") -> List[str]:
        """List files in directory"""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Check if connected to storage"""
        pass

    def read_memory(self, memory_id: UUID) -> Optional[Memory]:
        """Read memory file"""
        memory_data = self.read_file(f"memories/{memory_id}.json")
        if not memory_data:
            return None

        try:
            data = json.loads(memory_data.decode('utf-8'))
            data['memory_id'] = UUID(data['memory_id'])
            return Memory(**data)
        except Exception:
            return None

    def write_memory(self, memory: Memory) -> bool:
        """Write memory file"""
        memory_data = json.dumps(memory.model_dump(mode='json'), ensure_ascii=False)
        return self.write_file(f"memories/{memory.memory_id}.json", memory_data.encode('utf-8'))

    def delete_memory(self, memory_id: UUID) -> bool:
        """Delete memory file"""
        return self.delete_file(f"memories/{memory_id}.json")

    def list_memories(self) -> List[UUID]:
        """List all memory IDs"""
        memory_ids = []
        for filename in self.list_files("memories"):
            if filename.endswith('.json'):
                try:
                    memory_id = UUID(filename[:-5])
                    memory_ids.append(memory_id)
                except ValueError:
                    continue
        return memory_ids

    def health_check(self) -> Dict[str, Any]:
        """Check storage health"""
        return {
            "storage": self.name,
            "type": self.storage_type,
            "connected": self.is_connected(),
            "enabled": self.enabled
        }
