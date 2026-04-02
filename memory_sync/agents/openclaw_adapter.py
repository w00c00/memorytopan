"""OpenClaw agent adapter"""

from pathlib import Path
from typing import List, Optional, Dict, Any
from uuid import UUID
import json
from loguru import logger

from memory_sync.agents import LocalAgentAdapter
from memory_sync.models import Memory, AgentInfo


class OpenClawAdapter(LocalAgentAdapter):
    """Adapter for OpenClaw agent"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.agent_type = "openclaw"
        self.memory_path = Path(config.get('memory_path', '~/.openclaw/memories'))
        self.conversation_file = config.get('conversation_file', 'conversations.json')
        self.context_file = config.get('context_file', 'context.json')

    def connect(self) -> bool:
        """Connect to OpenClaw storage"""
        try:
            self.memory_path = self.memory_path.expanduser()
            self.memory_path.mkdir(parents=True, exist_ok=True)

            conversations_dir = self.memory_path / "conversations"
            conversations_dir.mkdir(exist_ok=True)

            self._connected = True
            logger.info(f"Connected to OpenClaw: {self.memory_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to OpenClaw: {e}")
            return False

    def read_memories(self) -> List[Memory]:
        """Read all OpenClaw memories/conversations"""
        memories = []

        if not self.memory_path.exists():
            return memories

        conversations_dir = self.memory_path / "conversations"
        if conversations_dir.exists():
            for conv_file in conversations_dir.glob("*.json"):
                try:
                    with open(conv_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)

                    if isinstance(data, list):
                        for item in data:
                            memory = self._convert_to_memory(item, str(conv_file))
                            if memory:
                                memories.append(memory)
                    elif isinstance(data, dict):
                        memory = self._convert_to_memory(data, str(conv_file))
                        if memory:
                            memories.append(memory)
                except Exception as e:
                    logger.warning(f"Failed to load conversation from {conv_file}: {e}")

        context_file = self.memory_path / self.context_file
        if context_file.exists():
            try:
                with open(context_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                memory = self._convert_to_memory(data, str(context_file))
                if memory:
                    memories.append(memory)
            except Exception as e:
                logger.warning(f"Failed to load context: {e}")

        return memories

    def _convert_to_memory(self, data: Dict[str, Any], source: str) -> Optional[Memory]:
        """Convert OpenClaw data format to Memory"""
        try:
            memory_id = data.get('id') or data.get('memory_id')
            if not memory_id:
                return None

            if isinstance(memory_id, str):
                memory_id = UUID(memory_id)

            content = data.get('content', '')
            if isinstance(content, (list, dict)):
                content = json.dumps(content, ensure_ascii=False)

            metadata = {
                'created_at': data.get('created_at', data.get('timestamp')),
                'updated_at': data.get('updated_at', data.get('timestamp')),
                'tags': data.get('tags', []),
                'category': data.get('category', 'conversation'),
                'importance': data.get('importance', 5),
                'source_agent': 'openclaw'
            }

            return Memory(
                memory_id=memory_id,
                agent_id=self.agent_id,
                content=content,
                metadata=metadata,
                version=data.get('version', 1)
            )
        except Exception as e:
            logger.warning(f"Failed to convert data to memory: {e}")
            return None

    def write_memory(self, memory: Memory) -> bool:
        """Write a memory to OpenClaw storage"""
        try:
            conversations_dir = self.memory_path / "conversations"
            conversations_dir.mkdir(parents=True, exist_ok=True)

            conv_file = conversations_dir / f"{memory.memory_id}.json"

            data = {
                'id': str(memory.memory_id),
                'content': memory.content,
                'created_at': memory.metadata.created_at.isoformat(),
                'updated_at': memory.metadata.updated_at.isoformat(),
                'tags': memory.metadata.tags,
                'category': memory.metadata.category or 'conversation',
                'importance': memory.metadata.importance,
                'version': memory.version
            }

            with open(conv_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            logger.error(f"Failed to write memory to OpenClaw: {e}")
            return False

    def get_info(self) -> AgentInfo:
        """Get OpenClaw agent information"""
        memories = self.read_memories()

        info = AgentInfo(
            agent_id=self.agent_id,
            name=self.name,
            agent_type=self.agent_type,
            enabled=self.enabled,
            memory_path=str(self.memory_path),
            memory_count=len(memories),
            capabilities=[
                "read_conversations",
                "write_conversations",
                "context_management",
                "tagging"
            ]
        )

        conversations_dir = self.memory_path / "conversations"
        if conversations_dir.exists():
            info.metadata['conversation_count'] = len(list(conversations_dir.glob("*.json")))

        return info

    def export_conversation(self, conversation_id: UUID) -> Optional[Dict[str, Any]]:
        """Export a specific conversation"""
        conv_file = self.memory_path / "conversations" / f"{conversation_id}.json"
        if not conv_file.exists():
            return None

        try:
            with open(conv_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to export conversation: {e}")
            return None

    def import_conversation(self, conversation_data: Dict[str, Any]) -> bool:
        """Import a conversation from data"""
        try:
            conversation_id = conversation_data.get('id', UUID)
            conv_file = self.memory_path / "conversations" / f"{conversation_id}.json"

            with open(conv_file, 'w', encoding='utf-8') as f:
                json.dump(conversation_data, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            logger.error(f"Failed to import conversation: {e}")
            return False
