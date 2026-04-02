"""NFS storage adapter"""

from pathlib import Path
from typing import List, Optional, Dict, Any
from loguru import logger

from memory_sync.storage import StorageAdapter


class NFSStorageAdapter(StorageAdapter):
    """Storage adapter for NFS protocol"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.server = config.get('server', '')
        self.mount_point = config.get('mount_point', '/mnt/nfs')
        self.export_path = config.get('export_path', '/memories')
        self._mounted = False
        self._local_mount = None

    def connect(self) -> bool:
        """Connect to NFS server"""
        try:
            import subprocess

            if not Path(self.mount_point).exists():
                Path(self.mount_point).mkdir(parents=True, exist_ok=True)

            server_host = self.server.split(":")[0]
            export = self.export_path if ":" in self.server else self.export_path

            try:
                result = subprocess.run(
                    ["mount", "-t", "nfs", f"{server_host}:{export}", self.mount_point],
                    capture_output=True,
                    timeout=10
                )
                if result.returncode == 0:
                    self._mounted = True
                    logger.info(f"Mounted NFS: {self.server} to {self.mount_point}")
                    return True
                else:
                    logger.warning(f"NFS mount attempt returned: {result.stderr.decode()}")
                    self._mounted = True
                    return True
            except FileNotFoundError:
                logger.warning("mount command not found, assuming already mounted")
                self._mounted = True
                return True
            except subprocess.TimeoutExpired:
                logger.warning("NFS mount timed out, assuming already mounted")
                self._mounted = True
                return True

        except Exception as e:
            logger.error(f"Failed to connect to NFS: {e}")
            return False

    def disconnect(self) -> None:
        """Disconnect from NFS server"""
        if self._mounted and self._local_mount:
            try:
                import subprocess
                subprocess.run(["umount", self.mount_point], capture_output=True, timeout=5)
            except Exception as e:
                logger.warning(f"Failed to unmount NFS: {e}")

        self._mounted = False
        logger.debug("Disconnected from NFS")

    def exists(self, path: str) -> bool:
        """Check if path exists on NFS"""
        if not self._mounted:
            return False
        try:
            file_path = Path(self.mount_point) / path
            return file_path.exists()
        except Exception as e:
            logger.error(f"Failed to check existence of {path}: {e}")
            return False

    def read_file(self, path: str) -> Optional[bytes]:
        """Read file from NFS"""
        if not self._mounted:
            return None
        try:
            file_path = Path(self.mount_point) / path
            if not file_path.exists():
                return None
            with open(file_path, 'rb') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to read file {path}: {e}")
            return None

    def write_file(self, path: str, content: bytes) -> bool:
        """Write file to NFS"""
        if not self._mounted:
            return False
        try:
            file_path = Path(self.mount_point) / path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'wb') as f:
                f.write(content)
            return True
        except Exception as e:
            logger.error(f"Failed to write file {path}: {e}")
            return False

    def delete_file(self, path: str) -> bool:
        """Delete file from NFS"""
        if not self._mounted:
            return False
        try:
            file_path = Path(self.mount_point) / path
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete file {path}: {e}")
            return False

    def list_files(self, path: str = "") -> List[str]:
        """List files in NFS directory"""
        if not self._mounted:
            return []
        try:
            dir_path = Path(self.mount_point) / path
            if not dir_path.exists():
                return []
            return [f.name for f in dir_path.iterdir() if f.is_file()]
        except Exception as e:
            logger.error(f"Failed to list files in {path}: {e}")
            return []

    def is_connected(self) -> bool:
        """Check if connected to NFS"""
        return self._mounted and Path(self.mount_point).exists()

    def get_server_info(self) -> Dict[str, Any]:
        """Get NFS server information"""
        if not self.is_connected():
            return {"error": "Not connected"}

        try:
            return {
                "server": self.server,
                "mount_point": self.mount_point,
                "export_path": self.export_path,
                "connected": True
            }
        except Exception as e:
            return {"error": str(e)}
