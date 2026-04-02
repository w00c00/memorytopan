"""Local file system storage adapter"""

from pathlib import Path
from typing import List, Optional, Dict, Any
from loguru import logger

from memory_sync.storage import StorageAdapter


class LocalStorageAdapter(StorageAdapter):
    """Storage adapter for local file system"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_path = Path(config.get('path', './memories'))
        self._connected = False

    def connect(self) -> bool:
        """Connect to local storage"""
        try:
            self.base_path.mkdir(parents=True, exist_ok=True)
            (self.base_path / "memories").mkdir(exist_ok=True)
            self._connected = True
            logger.info(f"Connected to local storage: {self.base_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to local storage: {e}")
            return False

    def disconnect(self) -> None:
        """Disconnect from local storage"""
        self._connected = False
        logger.debug("Disconnected from local storage")

    def exists(self, path: str) -> bool:
        """Check if path exists"""
        file_path = self.base_path / path
        return file_path.exists()

    def read_file(self, path: str) -> Optional[bytes]:
        """Read file from local storage"""
        try:
            file_path = self.base_path / path
            if not file_path.exists():
                return None
            with open(file_path, 'rb') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to read file {path}: {e}")
            return None

    def write_file(self, path: str, content: bytes) -> bool:
        """Write file to local storage"""
        try:
            file_path = self.base_path / path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'wb') as f:
                f.write(content)
            return True
        except Exception as e:
            logger.error(f"Failed to write file {path}: {e}")
            return False

    def delete_file(self, path: str) -> bool:
        """Delete file from local storage"""
        try:
            file_path = self.base_path / path
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete file {path}: {e}")
            return False

    def list_files(self, path: str = "") -> List[str]:
        """List files in local directory"""
        try:
            dir_path = self.base_path / path if path else self.base_path
            if not dir_path.exists():
                return []
            return [f.name for f in dir_path.iterdir() if f.is_file()]
        except Exception as e:
            logger.error(f"Failed to list files in {path}: {e}")
            return []

    def is_connected(self) -> bool:
        """Check if connected"""
        return self._connected

    def get_disk_usage(self) -> Dict[str, Any]:
        """Get disk usage information"""
        try:
            total, used, free = 0, 0, 0
            import shutil
            usage = shutil.disk_usage(self.base_path)
            return {
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": (usage.used / usage.total * 100) if usage.total > 0 else 0
            }
        except Exception as e:
            logger.error(f"Failed to get disk usage: {e}")
            return {"error": str(e)}
