# 记忆同步系统 (MemorySync)

## 1. 系统概述

### 1.1 目标
构建一个支持多Agent的记忆同步系统，实现：
- 多Agent间的记忆数据同步
- 支持网盘和网络存储协议（SMB/NFS/WebDAV）
- 双向/单向同步可选
- 按时间节点选择同步记忆点
- 兼容多种大模型和软件（OpenClaw、GeminiCLI等）

### 1.2 核心特性
- **存储无关性**: 支持本地、网盘、SMB、NFS、WebDAV等多种存储
- **同步灵活性**: 支持双向同步、单向同步（拉取/推送）
- **时间旅行**: 支持按时间节点选择同步点
- **多Agent支持**: 统一的API接口，兼容各种Agent软件
- **冲突处理**: 智能冲突检测和解决策略

## 2. 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                      CLI / API 层                        │
├─────────────────────────────────────────────────────────┤
│                    Agent Adapters                        │
│  ┌─────────┐ ┌───────────┐ ┌──────────┐ ┌─────────────┐  │
│  │OpenClaw │ │GeminiCLI  │ │Claude    │ │Custom Agent │  │
│  └─────────┘ └───────────┘ └──────────┘ └─────────────┘  │
├─────────────────────────────────────────────────────────┤
│                    Sync Engine                           │
│  ┌─────────────┐ ┌──────────────┐ ┌─────────────────┐    │
│  │Sync Manager │ │Conflict Mgr  │ │Version Control  │    │
│  └─────────────┘ └──────────────┘ └─────────────────┘    │
├─────────────────────────────────────────────────────────┤
│                   Memory Store                           │
│  ┌─────────────┐ ┌──────────────┐ ┌─────────────────┐    │
│  │Memory Index │ │Metadata Mgr  │ │Time Navigator   │    │
│  └─────────────┘ └──────────────┘ └─────────────────┘    │
├─────────────────────────────────────────────────────────┤
│                  Storage Adapters                        │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ │
│  │Local   │ │WebDAV  │ │SMB/CIFS│ │NFS     │ │Cloud   │ │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘ │
└─────────────────────────────────────────────────────────┘
```

## 3. 核心模块设计

### 3.1 记忆存储引擎 (MemoryStore)

#### 数据结构
```json
{
  "memory_id": "uuid",
  "agent_id": "agent-001",
  "content": "记忆内容",
  "metadata": {
    "created_at": "2026-04-02T10:00:00Z",
    "updated_at": "2026-04-02T10:30:00Z",
    "tags": ["对话", "任务"],
    "category": "work",
    "importance": 5
  },
  "version": 3,
  "checksum": "sha256hash",
  "sync_status": "synced"
}
```

#### 索引结构
```json
{
  "index_id": "uuid",
  "memories": ["memory_id_1", "memory_id_2"],
  "last_sync": "2026-04-02T09:00:00Z",
  "pending_changes": []
}
```

### 3.2 时间节点管理 (TimeNavigator)

#### 时间节点定义
```json
{
  "checkpoint_id": "uuid",
  "timestamp": "2026-04-02T10:00:00Z",
  "label": "项目启动",
  "description": "开始新的记忆同步项目",
  "memory_snapshot": ["memory_id_list"],
  "parent_checkpoint": "parent_uuid"
}
```

#### 功能
- 创建时间节点快照
- 列出所有时间节点
- 基于时间节点恢复记忆
- 时间节点比较和差异分析

### 3.3 同步策略管理器 (SyncManager)

#### 同步模式
1. **双向同步 (Bidirectional)**
   - 两个节点互相拉取和推送
   - 冲突时使用配置策略

2. **单向同步 (Unidirectional)**
   - 拉取模式: 从源端拉取到本地
   - 推送模式: 从本地上推到源端

#### 同步流程
```
1. 扫描本地和远程索引
2. 计算差异（新增/修改/删除）
3. 应用同步策略
4. 处理冲突（如有）
5. 更新元数据
6. 验证同步结果
```

### 3.4 冲突处理 (ConflictManager)

#### 冲突类型
1. **同时修改**: 两个节点修改了同一记忆
2. **删除冲突**: 一方删除，一方修改
3. **重名冲突**: 同一标签下的记忆ID冲突

#### 解决策略
- `newest_wins`: 保留最新修改
- `keep_both`: 保留两个版本
- `manual`: 手动选择
- `source_wins`: 源端优先

### 3.5 存储适配器 (StorageAdapters)

#### 支持的存储类型

**1. 本地文件系统 (Local)**
```yaml
type: local
path: /path/to/memories
```

**2. WebDAV**
```yaml
type: webdav
url: https://example.com/webdav
username: user
password: pass
```

**3. SMB/CIFS**
```yaml
type: smb
server: //192.168.1.100/memories
username: user
password: pass
domain: WORKGROUP
```

**4. NFS**
```yaml
type: nfs
server: 192.168.1.100:/exports/memories
```

**5. 通用网络存储**
```yaml
type: network
protocol: custom
endpoint: storage://...
credentials: ...
```

## 4. Agent 适配器

### 4.1 OpenClaw 适配器

#### 接口实现
```python
class OpenClawAdapter:
    def read_memories(self) -> List[Memory]
    def write_memory(self, memory: Memory)
    def delete_memory(self, memory_id: str)
    def get_metadata(self) -> Dict
```

#### 配置示例
```yaml
agent:
  type: openclaw
  memory_path: ~/.openclaw/memories
  index_file: memories.json
```

### 4.2 GeminiCLI 适配器

#### 接口实现
```python
class GeminiCLIAdapter:
    def read_memories(self) -> List[Memory]
    def write_memory(self, memory: Memory)
    def sync_with_google_drive(self)
```

#### 配置示例
```yaml
agent:
  type: geminicli
  project_id: my-project
  storage_bucket: gs://my-bucket
```

### 4.3 自定义Agent接口

#### 标准接口定义
```python
class AgentAdapter(ABC):
    @abstractmethod
    def read_memories(self) -> List[Memory]:
        pass
    
    @abstractmethod
    def write_memory(self, memory: Memory) -> bool:
        pass
    
    @abstractmethod
    def delete_memory(self, memory_id: str) -> bool:
        pass
    
    @abstractmethod
    def get_capabilities(self) -> AgentCapabilities:
        pass
```

## 5. CLI 工具设计

### 5.1 命令结构

```
memory-sync [COMMAND] [OPTIONS]

Commands:
  init              初始化记忆同步系统
  sync              执行同步操作
  checkpoints       管理时间节点
  agents            管理连接的Agent
  status            显示同步状态
  resolve           解决冲突
  config            编辑配置文件
```

### 5.2 主要命令

#### 同步命令
```bash
# 完整同步
memory-sync sync --source webdav://server/memories --mode bidirectional

# 单向拉取
memory-sync sync --source smb://server/memories --mode pull

# 单向上传
memory-sync sync --source local://./memories --mode push

# 按时间节点同步
memory-sync sync --checkpoint 2026-04-01 --source cloud://...

# 同步特定标签的记忆
memory-sync sync --tags "work,important" --source cloud://...
```

#### 时间节点命令
```bash
# 创建时间节点
memory-sync checkpoints create --label "项目阶段1" --description "完成需求分析"

# 列出时间节点
memory-sync checkpoints list

# 恢复到时间节点
memory-sync checkpoints restore --checkpoint 2026-04-01

# 比较时间节点
memory-sync checkpoints diff --from 2026-04-01 --to 2026-04-02
```

#### Agent管理命令
```bash
# 列出已连接的Agent
memory-sync agents list

# 添加新的Agent
memory-sync agents add --name openclaw --type openclaw --config openclaw.yaml

# 测试Agent连接
memory-sync agents test --agent agent-001

# 移除Agent
memory-sync agents remove --agent agent-001
```

## 6. 配置文件设计

### 6.1 全局配置 (config.yaml)

```yaml
system:
  name: "MemorySync"
  version: "1.0.0"
  data_dir: "./data"
  
sync:
  default_mode: "bidirectional"
  conflict_strategy: "newest_wins"
  auto_sync_interval: 300  # 秒
  verify_checksums: true

storage:
  local:
    path: "./memories"
  remote:
    - name: "cloud-backup"
      type: "webdav"
      url: "https://dav.example.com/memories"
      auto_connect: true

agents:
  - name: "openclaw"
    type: "openclaw"
    enabled: true
    priority: 1
  - name: "geminicli"
    type: "geminicli"
    enabled: true
    priority: 2

logging:
  level: "INFO"
  file: "./logs/memory-sync.log"
  max_size: "10MB"
```

### 6.2 Agent配置 (agents.d/openclaw.yaml)

```yaml
agent:
  id: "openclaw-001"
  name: "OpenClaw Primary"
  type: "openclaw"
  enabled: true

connection:
  memory_path: "/home/user/.openclaw/memories"
  index_file: "memories.json"
  watch_changes: true

sync:
  auto_sync: true
  include_patterns:
    - "*.json"
    - "*.md"
  exclude_patterns:
    - "*.tmp"
    - ".cache/*"
```

## 7. 数据流设计

### 7.1 完整同步流程

```
[Agent A]  ──┐
              │
              ├──> [Sync Engine] ──> [Conflict Resolution]
[Agent B]  ──┘                              │
                                          │
                                          v
                                  [Memory Store]
                                          │
                                          v
                                  [Storage Adapter]
                                          │
                                          v
                            [Remote Storage (WebDAV/SMB/NFS)]
```

### 7.2 同步状态机

```
[IDLE] --触发同步--> [SCANNING] --分析差异--> [SYNCING]
    ^                     |                       |
    |                     v                       v
    |               [CONFLICTS] <-------- [PAUSED]
    |                     |                       |
    |                     v                       |
    +----------- [RESOLVING] -----------> [COMPLETED]
```

## 8. 安全考虑

### 8.1 认证和授权
- 支持OAuth2.0 (WebDAV)
- 支持NTLM/Kerberos (SMB)
- 支持SSH密钥 (NFS)
- 支持API密钥

### 8.2 数据加密
- 传输加密 (TLS/SSL)
- 静态加密 (可选)
- 端到端加密 (可选)

### 8.3 访问控制
- 基于Agent的访问控制
- 基于标签的权限管理
- 操作审计日志

## 9. 性能优化

### 9.1 同步策略
- 增量同步 (仅同步变更)
- 压缩传输 (gzip/brotli)
- 并行传输 (多线程)
- 断点续传

### 9.2 索引优化
- 懒加载索引
- 索引压缩
- 缓存策略
- 增量索引更新

## 10. 扩展性设计

### 10.1 插件系统
- 自定义存储适配器
- 自定义Agent适配器
- 自定义冲突解决策略
- 自定义同步协议

### 10.2 钩子(Hooks)
```yaml
hooks:
  pre_sync:
    - script: "scripts/pre_sync.sh"
  post_sync:
    - script: "scripts/post_sync.sh"
  on_conflict:
    - script: "scripts/handle_conflict.sh"
```

## 11. 技术栈建议

### 11.1 核心语言
- **Python 3.10+**: 跨平台支持，丰富的库
- **TypeScript/Node.js**: Web集成

### 11.2 依赖库
- **存储访问**: pywebdav, smbprotocol, nfs-python
- **CLI框架**: Click, Typer
- **配置管理**: PyYAML, python-dotenv
- **加密**: cryptography, pycryptodome
- **日志**: structlog, loguru

### 11.3 测试框架
- **单元测试**: pytest
- **集成测试**: pytest-django, docker-compose
- **性能测试**: locust

## 12. 实施计划

### 阶段一：核心框架 (1-2周)
- [ ] 项目结构和基础配置
- [ ] 记忆存储引擎
- [ ] 基础CLI工具

### 阶段二：存储支持 (2-3周)
- [ ] 本地存储适配器
- [ ] WebDAV适配器
- [ ] SMB/CIFS适配器
- [ ] NFS适配器

### 阶段三：Agent集成 (2周)
- [ ] OpenClaw适配器
- [ ] GeminiCLI适配器
- [ ] 通用Agent接口

### 阶段四：高级功能 (2-3周)
- [ ] 时间节点管理
- [ ] 冲突处理
- [ ] 同步策略优化

### 阶段五：完善和测试 (2周)
- [ ] 完整测试
- [ ] 文档编写
- [ ] 性能优化

---

**版本**: 1.0.0
**创建日期**: 2026-04-02
**作者**: MemorySync Team
