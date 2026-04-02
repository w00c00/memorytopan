"""Storage adapter factory"""

from typing import Dict, Any, Optional
from loguru import logger

from memory_sync.storage import StorageAdapter
from memory_sync.storage.local_adapter import LocalStorageAdapter
from memory_sync.storage.webdav_adapter import WebDAVStorageAdapter
from memory_sync.storage.smb_adapter import SMBStorageAdapter
from memory_sync.storage.nfs_adapter import NFSStorageAdapter


class StorageFactory:
    """Factory for creating storage adapters"""

    _adapters = {
        'local': LocalStorageAdapter,
        'webdav': WebDAVStorageAdapter,
        'smb': SMBStorageAdapter,
        'cifs': SMBStorageAdapter,
        'nfs': NFSStorageAdapter,
    }

    @classmethod
    def create(cls, config: Dict[str, Any]) -> Optional[StorageAdapter]:
        """Create a storage adapter from configuration"""
        storage_type = config.get('type', 'local').lower()

        if storage_type not in cls._adapters:
            logger.error(f"Unknown storage type: {storage_type}")
            available = ', '.join(cls._adapters.keys())
            logger.info(f"Available storage types: {available}")
            return None

        adapter_class = cls._adapters[storage_type]
        return adapter_class(config)

    @classmethod
    def create_all(cls, configs: list) -> Dict[str, StorageAdapter]:
        """Create all storage adapters from configuration list"""
        adapters = {}

        for config in configs:
            name = config.get('name')
            if not name:
                logger.warning("Storage config missing name, skipping")
                continue

            adapter = cls.create(config)
            if adapter:
                adapters[name] = adapter
            else:
                logger.warning(f"Failed to create adapter: {name}")

        return adapters

    @classmethod
    def register(cls, storage_type: str, adapter_class: type) -> None:
        """Register a custom storage adapter"""
        if not issubclass(adapter_class, StorageAdapter):
            raise TypeError("Adapter must inherit from StorageAdapter")

        cls._adapters[storage_type.lower()] = adapter_class
        logger.info(f"Registered custom storage adapter: {storage_type}")

    @classmethod
    def get_available_types(cls) -> list:
        """Get list of available storage types"""
        return list(cls._adapters.keys())
