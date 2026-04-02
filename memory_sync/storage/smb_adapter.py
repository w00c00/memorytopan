"""SMB/CIFS storage adapter"""

from typing import List, Optional, Dict, Any
from loguru import logger

from memory_sync.storage import StorageAdapter


class SMBStorageAdapter(StorageAdapter):
    """Storage adapter for SMB/CIFS protocol"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.server = config.get('server', '')
        self.username = config.get('username', '')
        self.password = config.get('password', '')
        self.domain = config.get('domain', 'WORKGROUP')
        self.base_share = config.get('base_share', '/memories')
        self.connection = None
        self._connected = False

    def connect(self) -> bool:
        """Connect to SMB server"""
        try:
            import smbprotocol

            self.connection = smbprotocol.Connection(
                self.server.replace("//", "").split("/")[0],
                username=self.username,
                password=self.password,
                domain=self.domain
            )
            self.connection.connect()
            self._connected = True
            logger.info(f"Connected to SMB: {self.server}")
            return True
        except ImportError:
            logger.error("smbprotocol not installed. Install with: pip install smbprotocol")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to SMB: {e}")
            return False

    def disconnect(self) -> None:
        """Disconnect from SMB server"""
        if self.connection:
            try:
                self.connection.disconnect()
            except Exception:
                pass
        self.connection = None
        self._connected = False
        logger.debug("Disconnected from SMB")

    def exists(self, path: str) -> bool:
        """Check if path exists on SMB"""
        if not self.connection:
            return False
        try:
            share_name = self.server.split("/")[-1] if "/" in self.server else self.server
            full_path = f"{self.base_share}/{path}"
            return self.connection.exists(share_name, full_path)
        except Exception as e:
            logger.error(f"Failed to check existence of {path}: {e}")
            return False

    def read_file(self, path: str) -> Optional[bytes]:
        """Read file from SMB"""
        if not self.connection:
            return None
        try:
            share_name = self.server.split("/")[-1] if "/" in self.server else self.server
            full_path = f"{self.base_share}/{path}"

            import io
            buffer = io.BytesIO()
            self.connection.read(share_name, full_path, buffer)
            return buffer.getvalue()
        except Exception as e:
            logger.error(f"Failed to read file {path}: {e}")
            return None

    def write_file(self, path: str, content: bytes) -> bool:
        """Write file to SMB"""
        if not self.connection:
            return False
        try:
            share_name = self.server.split("/")[-1] if "/" in self.server else self.server
            full_path = f"{self.base_share}/{path}"

            import io
            buffer = io.BytesIO(content)
            self.connection.write(share_name, full_path, buffer)

            return True
        except Exception as e:
            logger.error(f"Failed to write file {path}: {e}")
            return False

    def delete_file(self, path: str) -> bool:
        """Delete file from SMB"""
        if not self.connection:
            return False
        try:
            share_name = self.server.split("/")[-1] if "/" in self.server else self.server
            full_path = f"{self.base_share}/{path}"

            if self.exists(path):
                self.connection.delete(share_name, full_path)
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete file {path}: {e}")
            return False

    def list_files(self, path: str = "") -> List[str]:
        """List files in SMB directory"""
        if not self.connection:
            return []
        try:
            share_name = self.server.split("/")[-1] if "/" in self.server else self.server
            full_path = f"{self.base_share}/{path}" if path else self.base_share

            files = []
            for entry in self.connection.list(share_name, full_path):
                if not entry.is_directory():
                    files.append(entry.filename)
            return files
        except Exception as e:
            logger.error(f"Failed to list files in {path}: {e}")
            return []

    def is_connected(self) -> bool:
        """Check if connected to SMB"""
        return self._connected and self.connection is not None

    def get_server_info(self) -> Dict[str, Any]:
        """Get SMB server information"""
        if not self.is_connected():
            return {"error": "Not connected"}

        try:
            return {
                "server": self.server,
                "base_share": self.base_share,
                "domain": self.domain,
                "connected": True
            }
        except Exception as e:
            return {"error": str(e)}
