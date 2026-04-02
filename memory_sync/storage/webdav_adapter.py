"""WebDAV storage adapter"""

from typing import List, Optional, Dict, Any
from loguru import logger

from memory_sync.storage import StorageAdapter


class WebDAVStorageAdapter(StorageAdapter):
    """Storage adapter for WebDAV protocol"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.url = config.get('url', '')
        self.username = config.get('username', '')
        self.password = config.get('password', '')
        self.base_path = config.get('base_path', '/')
        self.client = None
        self._connected = False

    def connect(self) -> bool:
        """Connect to WebDAV server"""
        try:
            from webdav3.client import Client

            options = {
                'webdav_hostname': self.url,
                'webdav_login': self.username,
                'webdav_password': self.password
            }

            self.client = Client(options)
            if not self.client.check(self.base_path):
                self.client.mkdir(self.base_path)
            if not self.client.check(f"{self.base_path}/memories"):
                self.client.mkdir(f"{self.base_path}/memories")

            self._connected = True
            logger.info(f"Connected to WebDAV: {self.url}")
            return True
        except ImportError:
            logger.error("webdav3.client not installed. Install with: pip install webdav3.client")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to WebDAV: {e}")
            return False

    def disconnect(self) -> None:
        """Disconnect from WebDAV server"""
        self.client = None
        self._connected = False
        logger.debug("Disconnected from WebDAV")

    def exists(self, path: str) -> bool:
        """Check if path exists on WebDAV"""
        if not self.client:
            return False
        try:
            full_path = f"{self.base_path}/{path}"
            return self.client.check(full_path)
        except Exception as e:
            logger.error(f"Failed to check existence of {path}: {e}")
            return False

    def read_file(self, path: str) -> Optional[bytes]:
        """Read file from WebDAV"""
        if not self.client:
            return None
        try:
            full_path = f"{self.base_path}/{path}"
            if not self.client.check(full_path):
                return None

            import tempfile
            import os

            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                tmp_path = tmp.name

            self.client.download_sync(remote_path=full_path, local_path=tmp_path)

            with open(tmp_path, 'rb') as f:
                content = f.read()

            os.unlink(tmp_path)
            return content
        except Exception as e:
            logger.error(f"Failed to read file {path}: {e}")
            return None

    def write_file(self, path: str, content: bytes) -> bool:
        """Write file to WebDAV"""
        if not self.client:
            return False
        try:
            import tempfile
            import os

            full_path = f"{self.base_path}/{path}"
            dir_path = "/".join(full_path.split("/")[:-1])

            if not self.client.check(dir_path):
                self.client.mkdir(dir_path)

            with tempfile.NamedTemporaryFile(delete=False, mode='wb') as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            self.client.upload_sync(remote_path=full_path, local_path=tmp_path)
            os.unlink(tmp_path)

            return True
        except Exception as e:
            logger.error(f"Failed to write file {path}: {e}")
            return False

    def delete_file(self, path: str) -> bool:
        """Delete file from WebDAV"""
        if not self.client:
            return False
        try:
            full_path = f"{self.base_path}/{path}"
            if self.client.check(full_path):
                self.client.clean(full_path)
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete file {path}: {e}")
            return False

    def list_files(self, path: str = "") -> List[str]:
        """List files in WebDAV directory"""
        if not self.client:
            return []
        try:
            full_path = f"{self.base_path}/{path}" if path else self.base_path
            if not self.client.check(full_path):
                return []

            files = self.client.list(full_path)
            return [f.split("/")[-1] for f in files if f]
        except Exception as e:
            logger.error(f"Failed to list files in {path}: {e}")
            return []

    def is_connected(self) -> bool:
        """Check if connected to WebDAV"""
        return self._connected and self.client is not None

    def get_server_info(self) -> Dict[str, Any]:
        """Get WebDAV server information"""
        if not self.is_connected():
            return {"error": "Not connected"}

        try:
            return {
                "url": self.url,
                "base_path": self.base_path,
                "connected": True
            }
        except Exception as e:
            return {"error": str(e)}
