"""GeminiCLI agent adapter"""

from pathlib import Path
from typing import List, Optional, Dict, Any
from uuid import UUID
import json
import subprocess
from loguru import logger

from memory_sync.agents import LocalAgentAdapter
from memory_sync.models import Memory, AgentInfo


class GeminiCLIAdapter(LocalAgentAdapter):
    """Adapter for GeminiCLI agent"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.agent_type = "geminicli"
        self.memory_path = Path(config.get('memory_path', '~/.gemini/memories'))
        self.project_id = config.get('project_id', 'default')
        self.storage_bucket = config.get('storage_bucket', None)
        self.gemini_cli_path = config.get('gemini_cli_path', 'gemini')

    def connect(self) -> bool:
        """Connect to GeminiCLI storage"""
        try:
            self.memory_path = self.memory_path.expanduser()
            self.memory_path.mkdir(parents=True, exist_ok=True)

            project_dir = self.memory_path / self.project_id
            project_dir.mkdir(exist_ok=True)

            history_dir = project_dir / "history"
            history_dir.mkdir(exist_ok=True)

            self._connected = True
            logger.info(f"Connected to GeminiCLI: {project_dir}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to GeminiCLI: {e}")
            return False

    def read_memories(self) -> List[Memory]:
        """Read all GeminiCLI memories/history"""
        memories = []

        project_dir = self.memory_path / self.project_id
        if not project_dir.exists():
            return memories

        history_dir = project_dir / "history"
        if history_dir.exists():
            for history_file in history_dir.glob("*.json"):
                try:
                    with open(history_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)

                    if isinstance(data, list):
                        for item in data:
                            memory = self._convert_to_memory(item, str(history_file))
                            if memory:
                                memories.append(memory)
                    elif isinstance(data, dict):
                        memory = self._convert_to_memory(data, str(history_file))
                        if memory:
                            memories.append(memory)
                except Exception as e:
                    logger.warning(f"Failed to load history from {history_file}: {e}")

        return memories

    def _convert_to_memory(self, data: Dict[str, Any], source: str) -> Optional[Memory]:
        """Convert GeminiCLI data format to Memory"""
        try:
            memory_id = data.get('id') or data.get('memory_id') or data.get('conversation_id')
            if not memory_id:
                return None

            if isinstance(memory_id, str):
                memory_id = UUID(memory_id)

            content = data.get('content', data.get('message', data.get('text', '')))
            if isinstance(content, (list, dict)):
                content = json.dumps(content, ensure_ascii=False)

            model = data.get('model', 'gemini')
            turn = data.get('turn', data.get('turn_number', 1))

            metadata = {
                'created_at': data.get('created_at', data.get('timestamp', data.get('time'))),
                'updated_at': data.get('updated_at', data.get('timestamp', data.get('time'))),
                'tags': data.get('tags', [model]),
                'category': data.get('category', 'chat'),
                'importance': data.get('importance', 5),
                'source_agent': 'gemini',
                'custom': {
                    'model': model,
                    'turn': turn,
                    'project_id': self.project_id
                }
            }

            return Memory(
                memory_id=memory_id,
                agent_id=self.agent_id,
                content=content,
                metadata=metadata,
                version=data.get('version', 1)
            )
        except Exception as e:
            logger.warning(f"Failed to convert GeminiCLI data to memory: {e}")
            return None

    def write_memory(self, memory: Memory) -> bool:
        """Write a memory to GeminiCLI storage"""
        try:
            project_dir = self.memory_path / self.project_id
            project_dir.mkdir(parents=True, exist_ok=True)

            history_dir = project_dir / "history"
            history_dir.mkdir(exist_ok=True)

            history_file = history_dir / f"{memory.memory_id}.json"

            data = {
                'id': str(memory.memory_id),
                'content': memory.content,
                'created_at': memory.metadata.created_at.isoformat(),
                'updated_at': memory.metadata.updated_at.isoformat(),
                'tags': memory.metadata.tags,
                'category': memory.metadata.category or 'chat',
                'importance': memory.metadata.importance,
                'version': memory.version,
                'model': memory.metadata.custom.get('model', 'gemini'),
                'project_id': self.project_id
            }

            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            logger.error(f"Failed to write memory to GeminiCLI: {e}")
            return False

    def get_info(self) -> AgentInfo:
        """Get GeminiCLI agent information"""
        memories = self.read_memories()

        info = AgentInfo(
            agent_id=self.agent_id,
            name=self.name,
            agent_type=self.agent_type,
            enabled=self.enabled,
            memory_path=str(self.memory_path / self.project_id),
            memory_count=len(memories),
            capabilities=[
                "chat_history",
                "project_management",
                "model_specific",
                "google_drive_sync"
            ],
            metadata={
                'project_id': self.project_id,
                'storage_bucket': self.storage_bucket
            }
        )

        return info

    def sync_with_google_drive(self) -> bool:
        """Sync memories with Google Drive (if configured)"""
        if not self.storage_bucket:
            logger.warning("No Google Drive bucket configured")
            return False

        try:
            result = subprocess.run(
                [self.gemini_cli_path, 'sync', '--project', self.project_id],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                logger.info(f"Synced with Google Drive: {self.storage_bucket}")
                return True
            else:
                logger.error(f"Google Drive sync failed: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            logger.error("Google Drive sync timed out")
            return False
        except FileNotFoundError:
            logger.error(f"GeminiCLI not found at: {self.gemini_cli_path}")
            return False
        except Exception as e:
            logger.error(f"Failed to sync with Google Drive: {e}")
            return False

    def list_projects(self) -> List[str]:
        """List all Gemini projects"""
        if not self.memory_path.exists():
            return []

        projects = []
        for item in self.memory_path.iterdir():
            if item.is_dir() and (item / "history").exists():
                projects.append(item.name)

        return projects
