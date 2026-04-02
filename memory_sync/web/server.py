"""FastAPI web server for MemorySync WebUI"""

import sys
import io
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime
import uvicorn
import asyncio
from loguru import logger

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from memory_sync.config import Config
from memory_sync.memory_store import MemoryStore
from memory_sync.sync_engine import SyncEngine, SyncMode
from memory_sync.storage.factory import StorageFactory
from memory_sync.models import Memory, Checkpoint, SyncStatus


class MemoryCreate(BaseModel):
    agent_id: str
    content: str
    tags: List[str] = []
    category: Optional[str] = None
    importance: int = 5


class SyncRequest(BaseModel):
    source: str
    target: Optional[str] = None
    mode: str = "bidirectional"
    checkpoint_id: Optional[str] = None
    tags: Optional[List[str]] = None
    agent_id: Optional[str] = None


class CheckpointCreate(BaseModel):
    label: str
    description: Optional[str] = None
    agent_id: Optional[str] = None


class CheckpointRestore(BaseModel):
    checkpoint_id: str
    target_agent_id: Optional[str] = None
    create_backup: bool = True


class WebApp:
    """Web application for MemorySync"""

    def __init__(self, config_path: str = "config.yaml"):
        self.config = Config.load(config_path)
        self.store = MemoryStore(Path(self.config.system.data_dir))
        self.sync_engine = SyncEngine(self.config, self.store)
        self._timezone = self.config.system.timezone
        self._setup_timezone()
        self.app = self._create_app()

    def _setup_timezone(self):
        """Setup timezone for the application"""
        try:
            from zoneinfo import ZoneInfo
            self._tz = ZoneInfo(self._timezone)
        except ImportError:
            try:
                import pytz
                self._tz = pytz.timezone(self._timezone)
            except ImportError:
                logger.warning("pytz not installed, using UTC")
                self._tz = None

    def to_local_time(self, dt: datetime) -> str:
        """Convert UTC datetime to configured timezone"""
        if dt is None:
            return None
        if self._tz:
            try:
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=datetime.timezone.utc)
                local_dt = dt.astimezone(self._tz)
                return local_dt.isoformat()
            except Exception as e:
                logger.warning(f"Timezone conversion failed: {e}")
        return dt.isoformat()

    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        app = FastAPI(
            title="MemorySync WebUI",
            description="Multi-agent Memory Synchronization System",
            version="1.0.0"
        )

        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        self._add_routes(app)

        static_path = Path(__file__).parent / "static"
        if static_path.exists():
            app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

        @app.get("/", response_class=HTMLResponse)
        async def root():
            """Serve the main HTML page"""
            html_path = Path(__file__).parent / "templates" / "index.html"
            if html_path.exists():
                return HTMLResponse(content=html_path.read_text(encoding='utf-8'), status_code=200)
            return HTMLResponse(content=self._get_default_html(), status_code=200)

        @app.get("/api/health")
        async def health_check():
            """Health check endpoint"""
            return {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": self.to_local_time(datetime.utcnow()),
                "timezone": self._timezone
            }

        return app

    def _add_routes(self, app: FastAPI):
        """Add API routes"""

        @app.get("/api/status")
        async def get_status():
            """Get system status"""
            try:
                memories = self.store.list_memories()
                checkpoints = self.store.list_checkpoints()

                by_agent = {}
                for m in memories:
                    agent = m.agent_id
                    by_agent[agent] = by_agent.get(agent, 0) + 1

                return {
                    "total_memories": len(memories),
                    "total_checkpoints": len(checkpoints),
                    "by_agent": by_agent,
                    "last_updated": self.to_local_time(datetime.utcnow()),
                    "timezone": self._timezone
                }
            except Exception as e:
                logger.error(f"Failed to get status: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.get("/api/storages")
        async def get_storages():
            """Get storage status"""
            try:
                storages = []

                local_config = self.config.storage.get('local', {})
                adapter = StorageFactory.create({
                    'name': 'local',
                    'type': 'local',
                    'path': local_config.get('path', './memories'),
                    'enabled': local_config.get('enabled', True)
                })

                connected = adapter.connect() if adapter else False
                adapter.disconnect() if adapter else None

                storages.append({
                    'name': 'local',
                    'type': 'local',
                    'enabled': True,
                    'connected': connected,
                    'path': local_config.get('path', './memories')
                })

                for remote in self.config.storage.get('remote', []):
                    if remote.get('enabled'):
                        adapter = StorageFactory.create(remote)
                        connected = adapter.connect() if adapter else False
                        adapter.disconnect() if adapter else None

                        storages.append({
                            'name': remote.get('name'),
                            'type': remote.get('type'),
                            'enabled': True,
                            'connected': connected,
                            'server': remote.get('server') or remote.get('url')
                        })

                return storages
            except Exception as e:
                logger.error(f"Failed to get storages: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.get("/api/agents")
        async def get_agents():
            """Get agent status"""
            try:
                agents = []
                agents_dir = Path('./agents.d')

                if agents_dir.exists():
                    import yaml
                    for agent_file in agents_dir.glob('*.yaml'):
                        with open(agent_file, 'r') as f:
                            config = yaml.safe_load(f)
                        agent_info = config.get('agent', {})
                        agents.append({
                            'id': agent_info.get('id'),
                            'name': agent_info.get('name'),
                            'type': agent_info.get('type'),
                            'enabled': agent_info.get('enabled', True),
                            'memory_path': config.get('connection', {}).get('memory_path')
                        })

                return agents
            except Exception as e:
                logger.error(f"Failed to get agents: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.get("/api/memories")
        async def get_memories(
            agent_id: Optional[str] = None,
            tags: Optional[str] = None,
            limit: int = 100
        ):
            """Get memories"""
            try:
                tag_list = tags.split(',') if tags else None
                memories = self.store.list_memories(
                    agent_id=agent_id,
                    tags=tag_list
                )

                return [
                    {
                        'memory_id': str(m.memory_id),
                        'agent_id': m.agent_id,
                        'content': m.content,
                        'tags': m.metadata.tags,
                        'category': m.metadata.category,
                        'importance': m.metadata.importance,
                        'created_at': self.to_local_time(m.metadata.created_at),
                        'updated_at': self.to_local_time(m.metadata.updated_at),
                        'sync_status': m.sync_status.value,
                        'version': m.version,
                        'timezone': self._timezone
                    }
                    for m in memories[:limit]
                ]
            except Exception as e:
                logger.error(f"Failed to get memories: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.post("/api/memories")
        async def create_memory(memory_data: MemoryCreate):
            """Create a new memory"""
            try:
                from uuid import uuid4
                from memory_sync.models import MemoryMetadata

                memory = Memory(
                    memory_id=uuid4(),
                    agent_id=memory_data.agent_id,
                    content=memory_data.content,
                    metadata=MemoryMetadata(
                        tags=memory_data.tags,
                        category=memory_data.category,
                        importance=memory_data.importance
                    )
                )

                self.store.save_memory(memory)

                return {
                    'success': True,
                    'memory_id': str(memory.memory_id)
                }
            except Exception as e:
                logger.error(f"Failed to create memory: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.delete("/api/memories/{memory_id}")
        async def delete_memory(memory_id: str):
            """Delete a memory"""
            try:
                from uuid import UUID
                memory_uuid = UUID(memory_id)
                success = self.store.delete_memory(memory_uuid)

                return {'success': success}
            except Exception as e:
                logger.error(f"Failed to delete memory: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.get("/api/checkpoints")
        async def get_checkpoints():
            """Get all checkpoints"""
            try:
                checkpoints = self.store.list_checkpoints()

                return [
                    {
                        'checkpoint_id': str(c.checkpoint_id),
                        'label': c.label,
                        'description': c.description,
                        'memory_count': len(c.memory_ids),
                        'timestamp': self.to_local_time(c.timestamp),
                        'parent_checkpoint': str(c.parent_checkpoint) if c.parent_checkpoint else None,
                        'timezone': self._timezone
                    }
                    for c in checkpoints
                ]
            except Exception as e:
                logger.error(f"Failed to get checkpoints: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.post("/api/checkpoints")
        async def create_checkpoint(data: CheckpointCreate):
            """Create a new checkpoint"""
            try:
                checkpoint = self.store.create_checkpoint(
                    label=data.label,
                    description=data.description,
                    agent_id=data.agent_id
                )

                return {
                    'success': True,
                    'checkpoint_id': str(checkpoint.checkpoint_id)
                }
            except Exception as e:
                logger.error(f"Failed to create checkpoint: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.post("/api/checkpoints/restore")
        async def restore_checkpoint(data: CheckpointRestore):
            """Restore from a checkpoint"""
            try:
                from uuid import UUID

                checkpoint_id = UUID(data.checkpoint_id)
                restored = self.store.restore_checkpoint(
                    checkpoint_id=checkpoint_id,
                    target_agent_id=data.target_agent_id or 'default',
                    create_backup=data.create_backup
                )

                return {
                    'success': True,
                    'restored_count': len(restored)
                }
            except Exception as e:
                logger.error(f"Failed to restore checkpoint: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.post("/api/sync")
        async def sync_memories(sync_request: SyncRequest):
            """Perform synchronization"""
            try:
                source_config = self._get_storage_config(sync_request.source)
                if not source_config:
                    raise HTTPException(status_code=400, detail=f"Storage not found: {sync_request.source}")

                source_adapter = StorageFactory.create(source_config)
                if not source_adapter:
                    raise HTTPException(status_code=500, detail="Failed to create source adapter")

                target_adapter = None
                if sync_request.target:
                    target_config = self._get_storage_config(sync_request.target)
                    if target_config:
                        target_adapter = StorageFactory.create(target_config)

                mode = SyncMode(sync_request.mode)
                checkpoint_id = UUID(sync_request.checkpoint_id) if sync_request.checkpoint_id else None

                result = self.sync_engine.sync(
                    source_adapter=source_adapter,
                    target_adapter=target_adapter,
                    mode=mode,
                    agent_id=sync_request.agent_id,
                    tags=sync_request.tags,
                    checkpoint_id=checkpoint_id
                )

                return {
                    'success': result.success,
                    'synced_count': result.synced_count,
                    'conflict_count': result.conflict_count,
                    'error_count': result.error_count,
                    'duration': result.duration_seconds,
                    'errors': result.errors[:5]
                }
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Failed to sync: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.get("/api/sync/history")
        async def get_sync_history():
            """Get sync history"""
            try:
                history = []
                return history
            except Exception as e:
                logger.error(f"Failed to get sync history: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.get("/api/timezone")
        async def get_timezone():
            """Get current timezone settings"""
            return {
                'timezone': self._timezone,
                'available_timezones': [
                    'Asia/Shanghai',  # 北京时间
                    'Asia/Hong_Kong',  # 香港时间
                    'Asia/Tokyo',  # 东京时间
                    'Asia/Singapore',  # 新加坡时间
                    'America/New_York',  # 纽约时间
                    'America/Los_Angeles',  # 洛杉矶时间
                    'Europe/London',  # 伦敦时间
                    'Europe/Paris',  # 巴黎时间
                    'UTC'  # 世界标准时间
                ]
            }

        @app.post("/api/timezone")
        async def set_timezone(timezone: str = Query(..., description="Timezone to set")):
            """Set timezone (Note: This is a session setting, not persisted)"""
            valid_timezones = [
                'Asia/Shanghai', 'Asia/Hong_Kong', 'Asia/Tokyo', 'Asia/Singapore',
                'America/New_York', 'America/Los_Angeles', 'Europe/London',
                'Europe/Paris', 'UTC'
            ]

            if timezone not in valid_timezones:
                raise HTTPException(status_code=400, detail="Invalid timezone")

            try:
                from zoneinfo import ZoneInfo
                self._tz = ZoneInfo(timezone)
                self._timezone = timezone
                return {
                    'success': True,
                    'timezone': self._timezone
                }
            except ImportError:
                try:
                    import pytz
                    self._tz = pytz.timezone(timezone)
                    self._timezone = timezone
                    return {
                        'success': True,
                        'timezone': self._timezone
                    }
                except ImportError:
                    raise HTTPException(status_code=500, detail="Timezone library not available")

    def _get_storage_config(self, name: str) -> Optional[Dict[str, Any]]:
        """Get storage configuration by name"""
        if name == 'local':
            local_config = self.config.storage.get('local', {})
            return {
                'name': 'local',
                'type': 'local',
                'path': local_config.get('path', './memories'),
                'enabled': True
            }

        for remote in self.config.storage.get('remote', []):
            if remote.get('name') == name:
                return remote

        return None

    def _get_default_html(self) -> str:
        """Get default HTML if template not found"""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>MemorySync</title>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; }
                h1 { color: #333; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>MemorySync WebUI</h1>
                <p>Please ensure all static files are properly deployed.</p>
            </div>
        </body>
        </html>
        """

    def run(self, host: str = "0.0.0.0", port: int = 8080):
        """Run the web server"""
        import os
        os.environ['PYTHONIOENCODING'] = 'utf-8'

        uvicorn.run(
            self.app,
            host=host,
            port=port,
            log_level="info",
            proxy_headers=True,
            forwarded_allow_ips='*'
        )


def create_app(config_path: str = "config.yaml") -> FastAPI:
    """Create and return FastAPI app"""
    web_app = WebApp(config_path)
    return web_app.app


def run_server(config_path: str = "config.yaml", host: str = "0.0.0.0", port: int = 8080):
    """Run the web server"""
    web_app = WebApp(config_path)
    web_app.run(host=host, port=port)
