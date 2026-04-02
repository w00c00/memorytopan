"""Configuration management for memory sync system"""

import os
from pathlib import Path
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import yaml
from dotenv import load_dotenv


class StorageConfig(BaseModel):
    """Storage configuration"""
    enabled: bool = True
    path: Optional[str] = None
    type: str = "local"


class RemoteStorageConfig(StorageConfig):
    """Remote storage configuration"""
    url: Optional[str] = None
    server: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    domain: Optional[str] = None
    auto_connect: bool = False


class SyncConfig(BaseModel):
    """Synchronization configuration"""
    default_mode: str = "bidirectional"
    conflict_strategy: str = "newest_wins"
    auto_sync_interval: int = 300
    verify_checksums: bool = True
    compression: bool = True
    parallel_transfers: int = 4


class LoggingConfig(BaseModel):
    """Logging configuration"""
    level: str = "INFO"
    file: str = "./logs/memory-sync.log"
    max_size: str = "10MB"
    retention: str = "30 days"
    format: str = "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"


class SecurityConfig(BaseModel):
    """Security configuration"""
    encrypt_transfers: bool = False
    encrypt_at_rest: bool = False
    allowed_agent_ids: List[str] = Field(default_factory=list)


class SystemConfig(BaseModel):
    """System configuration"""
    name: str = "MemorySync"
    version: str = "1.0.0"
    data_dir: str = "./data"
    log_dir: str = "./logs"
    timezone: str = "Asia/Shanghai"  # 默认北京时间


class HooksConfig(BaseModel):
    """Hooks configuration"""
    pre_sync: List[str] = Field(default_factory=list)
    post_sync: List[str] = Field(default_factory=list)
    on_conflict: List[str] = Field(default_factory=list)


class Config(BaseModel):
    """Main configuration class"""
    system: SystemConfig = Field(default_factory=SystemConfig)
    sync: SyncConfig = Field(default_factory=SyncConfig)
    storage: Dict[str, Any] = Field(default_factory=dict)
    agents: Dict[str, Any] = Field(default_factory=dict)
    hooks: HooksConfig = Field(default_factory=HooksConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)

    @classmethod
    def load(cls, config_path: str = "config.yaml") -> "Config":
        """Load configuration from file"""
        config_file = Path(config_path)

        if not config_file.exists():
            default_config = cls()
            default_config.save(config_path)
            return default_config

        with open(config_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        load_dotenv()

        if data:
            for key in ['storage', 'agents']:
                if key in data and isinstance(data[key], dict):
                    if 'remote' in data[key] and isinstance(data[key]['remote'], list):
                        for remote in data[key]['remote']:
                            if 'username' in remote and remote['username']:
                                remote['username'] = os.getenv(f"{remote['name']}_USERNAME", remote['username'])
                            if 'password' in remote and remote['password']:
                                remote['password'] = os.getenv(f"{remote['name']}_PASSWORD", remote['password'])

        return cls(**data)

    def save(self, config_path: str = "config.yaml") -> None:
        """Save configuration to file"""
        config_file = Path(config_path)
        config_file.parent.mkdir(parents=True, exist_ok=True)

        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.model_dump(), f, default_flow_style=False, allow_unicode=True)

    def get_storage_path(self, storage_name: str = "local") -> Path:
        """Get storage path for given storage name"""
        if storage_name == "local":
            return Path(self.system.data_dir) / "memories"

        if storage_name in self.storage.get("remote", []):
            storage = self.storage["remote"][storage_name]
            if storage.type == "local":
                return Path(storage.path or self.system.data_dir)

        return Path(self.system.data_dir)

    def get_log_path(self) -> Path:
        """Get log file path"""
        log_path = Path(self.logging.file)
        if not log_path.is_absolute():
            log_path = Path.cwd() / log_path
        log_path.parent.mkdir(parents=True, exist_ok=True)
        return log_path

    def ensure_directories(self) -> None:
        """Ensure all necessary directories exist"""
        Path(self.system.data_dir).mkdir(parents=True, exist_ok=True)
        Path(self.system.log_dir).mkdir(parents=True, exist_ok=True)
        (Path(self.system.data_dir) / "memories").mkdir(exist_ok=True)
        (Path(self.system.data_dir) / "checkpoints").mkdir(exist_ok=True)
        (Path(self.system.data_dir) / "indexes").mkdir(exist_ok=True)
