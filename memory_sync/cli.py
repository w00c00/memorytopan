"""Command-line interface for memory sync system"""

import sys
from pathlib import Path
from typing import Optional
import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint
from loguru import logger
from datetime import datetime

from memory_sync.config import Config
from memory_sync.memory_store import MemoryStore
from memory_sync.sync_engine import SyncEngine, SyncMode
from memory_sync.storage.factory import StorageFactory
from memory_sync.agents.factory import AgentFactory
from memory_sync.models import Memory, MemoryMetadata, Checkpoint, SyncStatus


console = Console()


def setup_logging(config: Config):
    """Setup logging configuration"""
    logger.remove()
    logger.add(
        sys.stderr,
        level=config.logging.level,
        format=config.logging.format
    )
    logger.add(
        config.get_log_path(),
        level=config.logging.level,
        format=config.logging.format,
        rotation=config.logging.max_size,
        retention=config.logging.retention
    )


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """MemorySync - Multi-agent memory synchronization system"""
    pass


@cli.command()
@click.option('--config', default='config.yaml', help='Configuration file path')
def init(config):
    """Initialize memory sync system"""
    console.print(f"[bold blue]Initializing MemorySync...[/bold blue]")

    try:
        cfg = Config.load(config)
        cfg.ensure_directories()

        console.print(f"[green]✓[/green] System initialized")
        console.print(f"  Config: {Path(config).absolute()}")
        console.print(f"  Data dir: {cfg.system.data_dir}")
        console.print(f"  Log dir: {cfg.system.log_dir}")

        store = MemoryStore(Path(cfg.system.data_dir))
        console.print(f"[green]✓[/green] Memory store ready")

    except Exception as e:
        console.print(f"[red]✗[/red] Initialization failed: {e}")
        sys.exit(1)


@cli.command()
@click.option('--source', required=True, help='Source storage name or URL')
@click.option('--target', help='Target storage name (for bidirectional)')
@click.option('--mode', type=click.Choice(['pull', 'push', 'bidirectional']), default='bidirectional')
@click.option('--checkpoint', help='Checkpoint ID to sync from')
@click.option('--tags', help='Comma-separated tags to filter memories')
@click.option('--agent', help='Agent ID to sync')
@click.option('--config', default='config.yaml', help='Configuration file path')
def sync(source, target, mode, checkpoint, tags, agent, config):
    """Synchronize memories between storages"""
    console.print(f"[bold blue]Starting sync...[/bold blue]")
    console.print(f"  Source: {source}")
    console.print(f"  Mode: {mode}")

    try:
        cfg = Config.load(config)
        setup_logging(cfg)

        local_store = MemoryStore(Path(cfg.system.data_dir))
        sync_engine = SyncEngine(cfg, local_store)

        source_adapter = None
        target_adapter = None

        if source.startswith(('http://', 'https://', 'smb://', 'nfs://')):
            storage_config = {
                'name': 'remote',
                'type': 'webdav' if source.startswith('http') else 'local',
                'url': source if source.startswith('http') else None,
                'server': source if source.startswith(('smb://', 'nfs://')) else None,
                'enabled': True
            }
            source_adapter = StorageFactory.create(storage_config)
        else:
            if source == 'local':
                source_adapter = StorageFactory.create({
                    'name': 'local',
                    'type': 'local',
                    'path': cfg.storage.get('local', {}).get('path', './memories')
                })
            else:
                for remote in cfg.storage.get('remote', []):
                    if remote.get('name') == source:
                        source_adapter = StorageFactory.create(remote)
                        break

        if target:
            if target.startswith(('http://', 'https://', 'smb://', 'nfs://')):
                storage_config = {
                    'name': 'remote',
                    'type': 'webdav' if target.startswith('http') else 'local',
                    'url': target if target.startswith('http') else None,
                    'enabled': True
                }
                target_adapter = StorageFactory.create(storage_config)
            else:
                if target == 'local':
                    target_adapter = StorageFactory.create({
                        'name': 'local',
                        'type': 'local',
                        'path': cfg.storage.get('local', {}).get('path', './memories')
                    })
                else:
                    for remote in cfg.storage.get('remote', []):
                        if remote.get('name') == target:
                            target_adapter = StorageFactory.create(remote)
                            break

        if not source_adapter:
            console.print(f"[red]✗[/red] Source storage not found: {source}")
            sys.exit(1)

        sync_mode = SyncMode(mode)
        tag_list = [t.strip() for t in tags.split(',')] if tags else None
        checkpoint_id = None

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Syncing memories...", total=None)

            result = sync_engine.sync(
                source_adapter=source_adapter,
                target_adapter=target_adapter,
                mode=sync_mode,
                agent_id=agent,
                tags=tag_list,
                checkpoint_id=checkpoint_id
            )

            progress.update(task, completed=True)

        if result.success:
            console.print(f"[green]✓[/green] Sync completed successfully")
        else:
            console.print(f"[yellow]⚠[/yellow] Sync completed with errors")

        console.print(f"  Synced: {result.synced_count}")
        console.print(f"  Conflicts: {result.conflict_count}")
        console.print(f"  Errors: {result.error_count}")
        console.print(f"  Duration: {result.duration_seconds:.2f}s")

        if result.errors:
            console.print("\n[yellow]Errors:[/yellow]")
            for error in result.errors[:5]:
                console.print(f"  - {error}")

    except Exception as e:
        console.print(f"[red]✗[/red] Sync failed: {e}")
        sys.exit(1)


@cli.group()
def checkpoints():
    """Manage time checkpoints"""
    pass


@checkpoints.command('create')
@click.option('--label', required=True, help='Checkpoint label')
@click.option('--description', help='Checkpoint description')
@click.option('--agent', help='Agent ID to checkpoint')
@click.option('--config', default='config.yaml', help='Configuration file path')
def create_checkpoint(label, description, agent, config):
    """Create a new time checkpoint"""
    try:
        cfg = Config.load(config)
        store = MemoryStore(Path(cfg.system.data_dir))

        checkpoint = store.create_checkpoint(
            label=label,
            description=description,
            agent_id=agent
        )

        console.print(f"[green]✓[/green] Checkpoint created")
        console.print(f"  ID: {checkpoint.checkpoint_id}")
        console.print(f"  Label: {checkpoint.label}")
        console.print(f"  Memories: {len(checkpoint.memory_ids)}")
        console.print(f"  Timestamp: {checkpoint.timestamp}")

    except Exception as e:
        console.print(f"[red]✗[/red] Failed to create checkpoint: {e}")
        sys.exit(1)


@checkpoints.command('list')
@click.option('--config', default='config.yaml', help='Configuration file path')
def list_checkpoints(config):
    """List all checkpoints"""
    try:
        cfg = Config.load(config)
        store = MemoryStore(Path(cfg.system.data_dir))

        checkpoints = store.list_checkpoints()

        if not checkpoints:
            console.print("[yellow]No checkpoints found[/yellow]")
            return

        table = Table(title="Time Checkpoints")
        table.add_column("ID", style="cyan")
        table.add_column("Label", style="green")
        table.add_column("Timestamp", style="blue")
        table.add_column("Memories", justify="right")

        for cp in checkpoints:
            table.add_row(
                str(cp.checkpoint_id)[:8],
                cp.label,
                cp.timestamp.strftime("%Y-%m-%d %H:%M"),
                str(len(cp.memory_ids))
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]✗[/red] Failed to list checkpoints: {e}")
        sys.exit(1)


@checkpoints.command('restore')
@click.argument('checkpoint_id')
@click.option('--target-agent', help='Target agent ID')
@click.option('--backup/--no-backup', default=True, help='Create backup before restore')
@click.option('--config', default='config.yaml', help='Configuration file path')
def restore_checkpoint(checkpoint_id, target_agent, backup, config):
    """Restore memories from a checkpoint"""
    try:
        from uuid import UUID
        cp_id = UUID(checkpoint_id)

        cfg = Config.load(config)
        store = MemoryStore(Path(cfg.system.data_dir))

        restored = store.restore_checkpoint(
            checkpoint_id=cp_id,
            target_agent_id=target_agent or 'default',
            create_backup=backup
        )

        console.print(f"[green]✓[/green] Restored {len(restored)} memories")

    except Exception as e:
        console.print(f"[red]✗[/red] Failed to restore checkpoint: {e}")
        sys.exit(1)


@cli.group()
def agents():
    """Manage connected agents"""
    pass


@agents.command('list')
@click.option('--config', default='config.yaml', help='Configuration file path')
def list_agents(config):
    """List all connected agents"""
    try:
        cfg = Config.load(config)
        agent_configs = cfg.agents.get('configs_dir', './agents.d')

        if Path(agent_configs).exists():
            agent_files = list(Path(agent_configs).glob('*.yaml')) + list(Path(agent_configs).glob('*.yml'))
            adapters = {}

            for agent_file in agent_files:
                import yaml
                with open(agent_file, 'r') as f:
                    agent_config = yaml.safe_load(f)
                adapter = AgentFactory.create(agent_config)
                if adapter:
                    adapters[agent_config.get('name', agent_file.stem)] = adapter

            if not adapters:
                console.print("[yellow]No agents configured[/yellow]")
                return

            table = Table(title="Connected Agents")
            table.add_column("Name", style="cyan")
            table.add_column("Type", style="green")
            table.add_column("Enabled", justify="center")
            table.add_column("Memories", justify="right")
            table.add_column("Status", justify="center")

            for name, adapter in adapters.items():
                info = adapter.get_info()
                status = "[green]✓[/green]" if adapter.is_connected() else "[red]✗[/red]"
                enabled = "[green]✓[/green]" if info.enabled else "[red]✗[/red]"

                table.add_row(
                    name,
                    info.agent_type,
                    enabled,
                    str(info.memory_count),
                    status
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]✗[/red] Failed to list agents: {e}")
        sys.exit(1)


@agents.command('add')
@click.argument('name')
@click.argument('type')
@click.option('--config', default='config.yaml', help='Configuration file path')
@click.option('--memory-path', help='Memory storage path')
def add_agent(name, type, config, memory_path):
    """Add a new agent"""
    try:
        agent_config = {
            'name': name,
            'type': type,
            'enabled': True,
            'memory_path': memory_path or f'~/.{type}/memories'
        }

        import yaml
        agent_file = Path('./agents.d') / f'{name}.yaml'
        agent_file.parent.mkdir(exist_ok=True)

        with open(agent_file, 'w') as f:
            yaml.dump(agent_config, f)

        console.print(f"[green]✓[/green] Agent '{name}' added")
        console.print(f"  Config file: {agent_file}")

    except Exception as e:
        console.print(f"[red]✗[/red] Failed to add agent: {e}")
        sys.exit(1)


@cli.group()
def status():
    """Show sync status"""
    pass


@status.command('local')
@click.option('--config', default='config.yaml', help='Configuration file path')
def status_local(config):
    """Show local memory status"""
    try:
        cfg = Config.load(config)
        store = MemoryStore(Path(cfg.system.data_dir))

        memories = store.list_memories()
        checkpoints = store.list_checkpoints()

        console.print(f"[bold]Local Memory Status[/bold]\n")
        console.print(f"Total memories: {len(memories)}")
        console.print(f"Total checkpoints: {len(checkpoints)}")

        if memories:
            by_agent = {}
            for m in memories:
                agent = m.agent_id
                by_agent[agent] = by_agent.get(agent, 0) + 1

            console.print("\n[bold]By Agent:[/bold]")
            for agent, count in by_agent.items():
                console.print(f"  {agent}: {count}")

    except Exception as e:
        console.print(f"[red]✗[/red] Failed to get status: {e}")
        sys.exit(1)


@status.command('storages')
@click.option('--config', default='config.yaml', help='Configuration file path')
def status_storages(config):
    """Show storage status"""
    try:
        cfg = Config.load(config)

        table = Table(title="Storage Status")
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="green")
        table.add_column("Enabled", justify="center")
        table.add_column("Status", justify="center")

        local_config = cfg.storage.get('local', {})
        adapter = StorageFactory.create({
            'name': 'local',
            'type': 'local',
            'path': local_config.get('path', './memories'),
            'enabled': local_config.get('enabled', True)
        })

        if adapter and adapter.connect():
            status = "[green]✓[/green]"
            adapter.disconnect()
        else:
            status = "[red]✗[/red]"

        table.add_row("local", "local", "[green]✓[/green]", status)

        for remote in cfg.storage.get('remote', []):
            if remote.get('enabled'):
                adapter = StorageFactory.create(remote)
                if adapter and adapter.connect():
                    status = "[green]✓[/green]"
                    adapter.disconnect()
                else:
                    status = "[red]✗[/red]"
                table.add_row(remote['name'], remote['type'], "[green]✓[/green]", status)

        console.print(table)

    except Exception as e:
        console.print(f"[red]✗[/red] Failed to get storage status: {e}")
        sys.exit(1)


@cli.command()
@click.option('--config', default='config.yaml', help='Configuration file path')
def doctor(config):
    """Diagnose system health"""
    console.print("[bold]MemorySync Doctor[/bold]\n")

    issues = []

    try:
        cfg = Config.load(config)
        console.print("[green]✓[/green] Configuration loaded")
    except Exception as e:
        console.print(f"[red]✗[/red] Configuration error: {e}")
        issues.append("Configuration invalid")

    try:
        cfg.ensure_directories()
        console.print("[green]✓[/green] Directories exist")
    except Exception as e:
        console.print(f"[red]✗[/red] Directory error: {e}")
        issues.append("Cannot create directories")

    try:
        storage_types = StorageFactory.get_available_types()
        console.print(f"[green]✓[/green] Storage adapters: {', '.join(storage_types)}")
    except Exception as e:
        console.print(f"[red]✗[/red] Storage factory error: {e}")
        issues.append("Storage factory error")

    try:
        agent_types = AgentFactory.get_available_types()
        console.print(f"[green]✓[/green] Agent adapters: {', '.join(agent_types)}")
    except Exception as e:
        console.print(f"[red]✗[/red] Agent factory error: {e}")
        issues.append("Agent factory error")

    if not issues:
        console.print("\n[bold green]All checks passed![/bold green]")
    else:
        console.print(f"\n[bold yellow]Found {len(issues)} issue(s):[/bold yellow]")
        for issue in issues:
            console.print(f"  - {issue}")


@cli.command()
@click.option('--host', default='0.0.0.0', help='Host to bind to')
@click.option('--port', default=8080, help='Port to bind to')
@click.option('--config', default='config.yaml', help='Configuration file path')
def web(host, port, config):
    """Start the MemorySync WebUI"""
    console.print(f"[bold blue]Starting MemorySync WebUI...[/bold blue]")
    console.print(f"  Host: {host}")
    console.print(f"  Port: {port}")
    console.print(f"  URL: http://{host}:{port}")

    try:
        from memory_sync.web.server import run_server
        console.print(f"\n[green]✓[/green] WebUI is ready!")
        console.print(f"  Open your browser and navigate to: http://localhost:{port}")
        console.print(f"\n  Press Ctrl+C to stop the server\n")

        run_server(config_path=config, host=host, port=port)
    except ImportError as e:
        console.print(f"[red]✗[/red] Failed to import web module: {e}")
        console.print(f"[yellow]  Please install fastapi and uvicorn:[/yellow]")
        console.print(f"  pip install fastapi uvicorn")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]✗[/red] Failed to start web server: {e}")
        sys.exit(1)


def main():
    """Main entry point"""
    cli()


if __name__ == '__main__':
    main()
