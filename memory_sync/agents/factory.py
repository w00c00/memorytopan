"""Agent adapter factory"""

from typing import Dict, Any, Optional
from loguru import logger

from memory_sync.agents import AgentAdapter, LocalAgentAdapter, JSONFileAgentAdapter
from memory_sync.agents.openclaw_adapter import OpenClawAdapter
from memory_sync.agents.geminicli_adapter import GeminiCLIAdapter


class AgentFactory:
    """Factory for creating agent adapters"""

    _adapters = {
        'local': LocalAgentAdapter,
        'json': JSONFileAgentAdapter,
        'openclaw': OpenClawAdapter,
        'geminicli': GeminiCLIAdapter,
        'gemini': GeminiCLIAdapter,
    }

    @classmethod
    def create(cls, config: Dict[str, Any]) -> Optional[AgentAdapter]:
        """Create an agent adapter from configuration"""
        agent_type = config.get('type', 'local').lower()

        if agent_type not in cls._adapters:
            logger.error(f"Unknown agent type: {agent_type}")
            available = ', '.join(cls._adapters.keys())
            logger.info(f"Available agent types: {available}")
            return None

        adapter_class = cls._adapters[agent_type]
        return adapter_class(config)

    @classmethod
    def create_all(cls, configs: Dict[str, Any]) -> Dict[str, AgentAdapter]:
        """Create all agent adapters from configuration"""
        adapters = {}

        if not configs:
            return adapters

        for name, config in configs.items():
            if isinstance(config, dict):
                config['name'] = config.get('name', name)
                adapter = cls.create(config)
                if adapter:
                    adapters[name] = adapter
                else:
                    logger.warning(f"Failed to create adapter: {name}")
            else:
                logger.warning(f"Invalid config for agent {name}")

        return adapters

    @classmethod
    def register(cls, agent_type: str, adapter_class: type) -> None:
        """Register a custom agent adapter"""
        if not issubclass(adapter_class, AgentAdapter):
            raise TypeError("Adapter must inherit from AgentAdapter")

        cls._adapters[agent_type.lower()] = adapter_class
        logger.info(f"Registered custom agent adapter: {agent_type}")

    @classmethod
    def get_available_types(cls) -> list:
        """Get list of available agent types"""
        return list(cls._adapters.keys())
