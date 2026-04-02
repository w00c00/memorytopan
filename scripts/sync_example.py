"""Example scripts for memory sync"""

import sys
from pathlib import Path
from memory_sync.config import Config
from memory_sync.memory_store import MemoryStore
from memory_sync.sync_engine import SyncEngine, SyncMode
from memory_sync.storage.factory import StorageFactory
from memory_sync.models import Memory, MemoryMetadata


def example_basic_sync():
    """Example: Basic bidirectional sync"""
    config = Config.load('config.yaml')
    store = MemoryStore(Path(config.system.data_dir))
    sync_engine = SyncEngine(config, store)

    source = StorageFactory.create({
        'name': 'local',
        'type': 'local',
        'path': './memories'
    })

    target = StorageFactory.create({
        'name': 'webdav',
        'type': 'webdav',
        'url': 'https://dav.example.com/memories',
        'username': 'user',
        'password': 'pass'
    })

    result = sync_engine.sync(
        source_adapter=source,
        target_adapter=target,
        mode=SyncMode.BIDIRECTIONAL
    )

    print(f"Synced: {result.synced_count}, Conflicts: {result.conflict_count}")


def example_pull_from_checkpoint():
    """Example: Pull memories from a checkpoint"""
    from uuid import UUID

    config = Config.load('config.yaml')
    store = MemoryStore(Path(config.system.data_dir))
    sync_engine = SyncEngine(config, store)

    checkpoint_id = UUID('your-checkpoint-id-here')

    source = StorageFactory.create({
        'name': 'webdav',
        'type': 'webdav',
        'url': 'https://dav.example.com/memories',
        'username': 'user',
        'password': 'pass'
    })

    result = sync_engine.sync(
        source_adapter=source,
        mode=SyncMode.PULL,
        checkpoint_id=checkpoint_id
    )

    print(f"Pulled: {result.synced_count} memories from checkpoint")


def example_filtered_sync():
    """Example: Sync only specific tags"""
    config = Config.load('config.yaml')
    store = MemoryStore(Path(config.system.data_dir))
    sync_engine = SyncEngine(config, store)

    source = StorageFactory.create({
        'name': 'local',
        'type': 'local',
        'path': './memories'
    })

    result = sync_engine.sync(
        source_adapter=source,
        mode=SyncMode.PULL,
        tags=['important', 'work']
    )

    print(f"Synced: {result.synced_count} tagged memories")


def example_create_and_sync():
    """Example: Create memories and sync"""
    config = Config.load('config.yaml')
    store = MemoryStore(Path(config.system.data_dir))

    memory = Memory(
        agent_id='example-agent',
        content='This is a test memory',
        metadata=MemoryMetadata(
            tags=['test', 'example'],
            category='demo'
        )
    )

    store.save_memory(memory)
    print(f"Created memory: {memory.memory_id}")

    sync_engine = SyncEngine(config, store)
    source = StorageFactory.create({
        'name': 'local',
        'type': 'local',
        'path': './memories'
    })

    result = sync_engine.sync(
        source_adapter=source,
        mode=SyncMode.PUSH
    )

    print(f"Pushed: {result.synced_count} memories")


if __name__ == '__main__':
    print("Choose an example to run:")
    print("1. Basic bidirectional sync")
    print("2. Pull from checkpoint")
    print("3. Filtered sync by tags")
    print("4. Create and sync memories")

    choice = input("\nEnter choice (1-4): ")

    if choice == '1':
        example_basic_sync()
    elif choice == '2':
        example_pull_from_checkpoint()
    elif choice == '3':
        example_filtered_sync()
    elif choice == '4':
        example_create_and_sync()
    else:
        print("Invalid choice")
