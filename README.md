# MemorySync - 多Agent记忆同步系统

## 📖 项目简介

MemorySync 是一个强大的多Agent记忆同步系统，旨在帮助用户在不同的大模型Agent之间实现记忆的同步、备份和共享。

### 核心功能

- 🌐 **WebUI界面** - 现代化的Web界面，轻松管理记忆和同步
- 🔄 **多协议存储支持** - 支持本地磁盘、WebDAV、SMB/CIFS、NFS等多种网络存储协议
- 🔀 **灵活的同步模式** - 支持双向同步、单向拉取、单向推送三种模式
- ⏪ **时间节点管理** - 支持创建记忆快照、检查点恢复、时间旅行
- 🧠 **多Agent集成** - 支持OpenClaw、GeminiCLI等主流Agent的记忆格式
- 🏷️ **智能标签系统** - 支持按标签选择性同步记忆
- ⚡ **冲突自动处理** - 多种冲突解决策略可选
- 🔒 **安全可靠** - 支持TLS加密传输、数据校验
- 🛠️ **易于扩展** - 插件化架构，方便添加新的存储和Agent适配器

## 📋 系统要求

- **Python**: 3.10 或更高版本
- **操作系统**: Windows、macOS、Linux
- **网络**: 访问网络存储（如NAS、网盘）所需的连接

## 🚀 快速开始

### 1. 安装

#### 方式一：从源码安装（推荐）

```bash
# 克隆或下载项目后，进入目录
cd memorytopan

# 使用 pip 安装
pip install -e .

# 使用 pip install
pip install click pyyaml python-dotenv cryptography pydantic requests webdav3.client smbprotocol paramiko rich loguru fastapi uvicorn
```

#### 方式二：开发模式安装

```bash
pip install -e ".[dev]"
```

### 2. 初始化系统

```bash
# 初始化记忆同步系统
memory-sync init

# 运行系统诊断检查
memory-sync doctor
```

初始化后，系统会创建以下目录结构：

```
./
├── data/                  # 数据目录
│   ├── memories/         # 记忆存储
│   ├── indexes/          # 记忆索引
│   └── checkpoints/     # 时间检查点
├── logs/                 # 日志目录
├── agents.d/            # Agent配置文件
└── config.yaml          # 主配置文件
```

### 3. 基本配置

编辑 `config.yaml` 文件，配置你的存储和同步选项：

```yaml
# 系统配置
system:
  name: "MemorySync"
  version: "1.0.0"
  data_dir: "./data"
  log_dir: "./logs"

# 同步配置
sync:
  default_mode: "bidirectional"      # 默认同步模式：bidirectional/push/pull
  conflict_strategy: "newest_wins"  # 冲突解决策略
  auto_sync_interval: 300           # 自动同步间隔（秒）
  verify_checksums: true             # 是否校验数据完整性
  compression: true                  # 是否启用压缩
  parallel_transfers: 4             # 并行传输数

# 存储配置
storage:
  local:
    enabled: true
    path: "./memories"               # 本地存储路径
  
  remote:
    - name: "my-nextcloud"          # 存储名称
      type: "webdav"                # 存储类型
      enabled: true
      url: "https://your-nextcloud.com/remote.php/dav/files/username/memories"
      username: "username"
      password: "password"          # 建议使用环境变量
      auto_connect: true
    
    - name: "my-nas"
      type: "smb"
      enabled: false
      server: "//192.168.1.100/memories"
      username: "nas_user"
      password: "nas_password"
      domain: "WORKGROUP"
      auto_connect: false
    
    - name: "nfs-server"
      type: "nfs"
      enabled: false
      server: "192.168.1.100:/exports/memories"
      auto_connect: false
```

### 4. 使用环境变量

为了安全起见，建议将敏感信息存储在环境变量中。复制 `env.example` 为 `.env`：

```bash
cp env.example .env
```

编辑 `.env` 文件：

```bash
WEBDAV_USERNAME=your_webdav_username
WEBDAV_PASSWORD=your_webdav_password

SMB_USERNAME=your_smb_username
SMB_PASSWORD=your_smb_password
SMB_DOMAIN=WORKGROUP

GEMINI_API_KEY=your_gemini_api_key
```

然后在 `config.yaml` 中使用环境变量引用：

```yaml
remote:
  - name: "my-nextcloud"
    type: "webdav"
    url: "https://..."
    username: "${WEBDAV_USERNAME}"  # 或留空让系统从环境变量读取
    password: "${WEBDAV_PASSWORD}"
```

## 🌐 WebUI 界面

MemorySync 提供了一个现代化的Web界面，让你可以更直观地管理记忆和执行同步操作。

### 启动 WebUI

```bash
# 启动WebUI（默认端口8080）
memory-sync web

# 指定主机和端口
memory-sync web --host 127.0.0.1 --port 3000

# 使用自定义配置文件
memory-sync web --config /path/to/config.yaml
```

启动后，在浏览器中打开显示的URL（通常是 http://localhost:8080）。

### WebUI 功能

WebUI 提供了以下功能模块：

#### 📊 概览面板
- 系统状态统计
- 记忆总数、检查点数、存储位置、Agent数量
- 一键刷新

#### 💭 记忆管理
- 查看所有记忆列表
- 创建新记忆
- 删除记忆
- 按Agent、标签筛选

#### ⏪ 检查点管理
- 创建时间检查点
- 查看所有检查点历史
- 一键恢复到指定检查点

#### 🔄 同步中心
- 选择源存储和目标存储
- 选择同步模式（双向/拉取/推送）
- 按Agent和标签过滤
- 从指定检查点恢复
- 实时同步结果

#### 💾 存储管理
- 查看所有已配置的存储
- 显示连接状态
- 支持本地、WebDAV、SMB、NFS

#### 🤖 Agent管理
- 查看已连接的Agent
- 显示Agent类型和状态
- 快速查看Agent信息

#### ⚙️ 系统设置
- 🌍 **时区设置** - 支持多种时区，默认北京时间
- 配置默认同步模式
- 设置冲突解决策略
- 启用/禁用数据校验
- 启用/禁用压缩传输

**支持的时区：**
- 🇨🇳 北京时间 (Asia/Shanghai)
- 🇭🇰 香港时间 (Asia/Hong_Kong)
- 🇯🇵 东京时间 (Asia/Tokyo)
- 🇸🇬 新加坡时间 (Asia/Singapore)
- 🇺🇸 纽约时间 (America/New_York)
- 🇺🇸 洛杉矶时间 (America/Los_Angeles)
- 🇬🇧 伦敦时间 (Europe/London)
- 🇫🇷 巴黎时间 (Europe/Paris)
- 🌍 世界标准时间 (UTC)

### WebUI 截图预览

界面采用现代化的卡片式设计，支持：
- 📱 响应式布局，适配手机和电脑
- 🌙 渐变色主题，视觉友好
- ⚡ 实时状态更新
- 🎨 清晰的状态指示（已连接/未连接）

## 📖 详细使用指南

### 同步命令

#### 基本同步

```bash
# 双向同步本地和远程存储
memory-sync sync --source local --target my-nextcloud --mode bidirectional

# 单向拉取（从远程下载到本地）
memory-sync sync --source my-nextcloud --mode pull

# 单向上传（从本地上传到远程）
memory-sync sync --source local --target my-nextcloud --mode push
```

#### 按检查点同步

```bash
# 同步到指定检查点的记忆状态
memory-sync sync --source my-nextcloud --mode pull --checkpoint 550e8400-e29b-41d4-a716-446655440000
```

#### 按标签同步

```bash
# 只同步带有特定标签的记忆
memory-sync sync --source my-nextcloud --mode pull --tags "工作,重要"

# 同步多个标签（逗号分隔）
memory-sync sync --source my-nextcloud --mode pull --tags "工作,重要,项目A"
```

#### 按Agent过滤

```bash
# 只同步指定Agent的记忆
memory-sync sync --source my-nextcloud --mode pull --agent openclaw-001
```

### 检查点管理

检查点允许你创建记忆的时间快照，便于回溯和恢复。

#### 创建检查点

```bash
# 创建基本检查点
memory-sync checkpoints create --label "项目启动"

# 创建带描述的检查点
memory-sync checkpoints create --label "阶段一完成" --description "完成了需求分析和设计"

# 为特定Agent创建检查点
memory-sync checkpoints create --label "OpenClaw备份" --agent openclaw-001
```

#### 列出检查点

```bash
# 列出所有检查点
memory-sync checkpoints list
```

输出示例：

```
┌─────────────────────────────────────────────────────────────┐
│                      Time Checkpoints                        │
├──────────┬────────────────┬───────────────────┬────────────┤
│ ID        │ Label          │ Timestamp         │ Memories   │
├──────────┼────────────────┼───────────────────┼────────────┤
│ 550e8400  │ 项目启动        │ 2026-04-02 10:00  │ 15         │
│ a23b1234  │ 阶段一完成      │ 2026-04-02 15:30  │ 28         │
│ b34c2345  │ OpenClaw备份   │ 2026-04-02 18:00  │ 42         │
└──────────┴────────────────┴───────────────────┴────────────┘
```

#### 恢复检查点

```bash
# 恢复到检查点（自动创建备份）
memory-sync checkpoints restore 550e8400-e29b-41d4-a716-446655440000

# 恢复到指定Agent
memory-sync checkpoints restore 550e8400-e29b-41d4-a716-446655440000 --target-agent new-agent

# 恢复前不创建备份
memory-sync checkpoints restore 550e8400-e29b-41d4-a716-446655440000 --no-backup
```

### Agent管理

#### 列出已配置的Agent

```bash
memory-sync agents list
```

输出示例：

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                             Connected Agents                                  │
├──────────────┬────────────┬─────────┬───────────┬──────────────────────────┤
│ Name         │ Type       │ Enabled │ Memories  │ Status                   │
├──────────────┼────────────┼─────────┼───────────┼──────────────────────────┤
│ OpenClaw     │ openclaw   │   ✓     │ 42        │ ✓                        │
│ GeminiCLI    │ geminicli  │   ✓     │ 28        │ ✓                        │
└──────────────┴────────────┴─────────┴───────────┴──────────────────────────┘
```

#### 添加新的Agent

```bash
# 添加OpenClaw Agent
memory-sync agents add my-openclaw openclaw --memory-path ~/.openclaw/memories

# 添加GeminiCLI Agent
memory-sync agents add my-gemini geminicli --memory-path ~/.gemini/memories
```

#### 配置Agent

编辑 `agents.d/` 目录下的配置文件：

**agents.d/openclaw.yaml**

```yaml
agent:
  id: "openclaw-001"
  name: "OpenClaw Primary"
  type: "openclaw"
  enabled: true

connection:
  memory_path: "~/.openclaw/memories"
  conversation_file: "conversations.json"
  context_file: "context.json"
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

**agents.d/geminicli.yaml**

```yaml
agent:
  id: "geminicli-001"
  name: "GeminiCLI Primary"
  type: "geminicli"
  enabled: true

connection:
  memory_path: "~/.gemini/memories"
  project_id: "default"
  storage_bucket: null
  gemini_cli_path: "gemini"

sync:
  auto_sync: false
  sync_with_drive: false

project:
  default_model: "gemini-pro"
  temperature: 0.9
  max_tokens: 2048
```

### 状态查看

#### 查看本地状态

```bash
memory-sync status local
```

输出示例：

```
Local Memory Status

Total memories: 42
Total checkpoints: 3

By Agent:
  openclaw-001: 25
  geminicli-001: 17
```

#### 查看存储状态

```bash
memory-sync status storages
```

输出示例：

```
┌─────────────────────────────────────────────────────────────────┐
│                          Storage Status                          │
├─────────────┬─────────┬─────────┬──────────────────────────────┤
│ Name        │ Type    │ Enabled │ Status                       │
├─────────────┼─────────┼─────────┼──────────────────────────────┤
│ local       │ local   │   ✓     │ ✓                            │
│ my-nextcloud│ webdav  │   ✓     │ ✓                            │
│ my-nas      │ smb     │   ✓     │ ✗                            │
└─────────────┴─────────┴─────────┴──────────────────────────────┘
```

### 系统诊断

```bash
# 运行完整的系统诊断
memory-sync doctor
```

输出示例：

```
MemorySync Doctor

✓ Configuration loaded
✓ Directories exist
✓ Storage adapters: local, webdav, smb, nfs
✓ Agent adapters: local, json, openclaw, geminicli, gemini

All checks passed!
```

## 🔧 API 编程使用

除了命令行工具，你也可以在Python代码中使用MemorySync：

### 基本使用示例

```python
from pathlib import Path
from memory_sync.config import Config
from memory_sync.memory_store import MemoryStore
from memory_sync.sync_engine import SyncEngine, SyncMode
from memory_sync.storage.factory import StorageFactory
from memory_sync.models import Memory, MemoryMetadata

# 1. 加载配置
config = Config.load('config.yaml')

# 2. 初始化存储
store = MemoryStore(Path(config.system.data_dir))

# 3. 创建记忆
memory = Memory(
    agent_id='my-agent',
    content='这是一个测试记忆',
    metadata=MemoryMetadata(
        tags=['测试', '示例'],
        category='demo',
        importance=8
    )
)

# 4. 保存记忆
store.save_memory(memory)
print(f"Created memory: {memory.memory_id}")

# 5. 同步到远程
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

print(f"Synced: {result.synced_count} memories")
```

### 高级使用示例

#### 按检查点同步

```python
from uuid import UUID

checkpoint_id = UUID('550e8400-e29b-41d4-a716-446655440000')

result = sync_engine.sync(
    source_adapter=source,
    mode=SyncMode.PULL,
    checkpoint_id=checkpoint_id
)
```

#### 按标签过滤同步

```python
result = sync_engine.sync(
    source_adapter=source,
    mode=SyncMode.PULL,
    tags=['工作', '重要']
)
```

#### 创建和使用检查点

```python
# 创建检查点
checkpoint = store.create_checkpoint(
    label='重要备份',
    description='项目关键节点备份',
    agent_id='my-agent'
)

print(f"Checkpoint created: {checkpoint.checkpoint_id}")

# 恢复检查点
restored_memories = store.restore_checkpoint(
    checkpoint_id=checkpoint.checkpoint_id,
    target_agent_id='recovery-agent',
    create_backup=True
)

print(f"Restored {len(restored_memories)} memories")
```

## 📁 存储协议详解

### WebDAV

适合：Nextcloud、OwnCloud、坚果云等支持WebDAV的网盘服务

配置示例：

```yaml
remote:
  - name: "nextcloud"
    type: "webdav"
    url: "https://nextcloud.example.com/remote.php/dav/files/username/memories"
    username: "username"
    password: "password"
```

### SMB/CIFS

适合：Windows共享、NAS设备（群晖、威联通等）

配置示例：

```yaml
remote:
  - name: "nas"
    type: "smb"
    server: "//192.168.1.100/memories"
    username: "user"
    password: "pass"
    domain: "WORKGROUP"
```

### NFS

适合：Linux/Unix服务器

配置示例：

```yaml
remote:
  - name: "nfs-server"
    type: "nfs"
    server: "192.168.1.100:/exports/memories"
```

## 🤖 Agent适配器

### OpenClaw

OpenClaw 是一款强大的AI Agent工具，MemorySync支持：

- 读取/写入对话历史
- 上下文记忆同步
- 标签和分类管理
- 自定义元数据

### GeminiCLI

GeminiCLI 是Google Gemini的命令行工具，支持：

- 聊天历史同步
- 多项目管理
- Google Drive 集成（可选）
- 模型特定参数保存

## ⚙️ 高级配置

### 冲突解决策略

在 `config.yaml` 中配置：

```yaml
sync:
  conflict_strategy: "newest_wins"  # 可选：
                                      # newest_wins - 保留最新修改
                                      # keep_both   - 保留两个版本
                                      # manual      - 手动解决
                                      # source_wins - 源端优先
```

### 自动同步

启用定期自动同步：

```yaml
sync:
  auto_sync_interval: 300  # 秒，设置为0则禁用
```

### 钩子脚本

在关键操作时执行自定义脚本：

```yaml
hooks:
  pre_sync:
    - script: "scripts/pre_sync.sh"
  post_sync:
    - script: "scripts/post_sync.sh"
  on_conflict:
    - script: "scripts/handle_conflict.sh"
```

### 日志配置

```yaml
logging:
  level: "INFO"              # DEBUG, INFO, WARNING, ERROR
  file: "./logs/memory-sync.log"
  max_size: "10MB"           # 日志文件大小限制
  retention: "30 days"       # 日志保留时间
  format: "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}"
```

## 🐛 故障排除

### 常见问题

#### 1. 连接失败

```bash
# 检查存储连接状态
memory-sync status storages

# 测试特定存储
memory-sync doctor
```

#### 2. 同步缓慢

在配置中启用压缩和并行传输：

```yaml
sync:
  compression: true
  parallel_transfers: 8
```

#### 3. 冲突过多

考虑以下策略：

- 使用 `source_wins` 策略
- 设置更频繁的同步间隔
- 使用标签分离不同类型的记忆

#### 4. 忘记检查点

定期创建检查点：

```bash
# 手动创建
memory-sync checkpoints create --label "每周备份"

# 配合cron自动执行
0 0 * * 0 memory-sync checkpoints create --label "每周备份 $(date +\%Y-\%m-\%d)"
```

## 📊 项目结构

```
memorytopan/
├── config.yaml                    # 主配置文件
├── pyproject.toml                # Python项目配置
├── README.md                     # 本文档
├── MEMORY_SYNC_SYSTEM_DESIGN.md  # 系统设计文档
├── env.example                    # 环境变量示例
│
├── memory_sync/                   # 核心包
│   ├── __init__.py               # 包初始化
│   ├── models.py                 # 数据模型
│   ├── config.py                 # 配置管理
│   ├── memory_store.py           # 记忆存储引擎
│   ├── sync_engine.py            # 同步引擎
│   ├── cli.py                    # 命令行工具
│   │
│   ├── storage/                  # 存储适配器
│   │   ├── __init__.py
│   │   ├── base.py              # 基础适配器
│   │   ├── local_adapter.py     # 本地存储
│   │   ├── webdav_adapter.py    # WebDAV协议
│   │   ├── smb_adapter.py       # SMB/CIFS协议
│   │   ├── nfs_adapter.py       # NFS协议
│   │   └── factory.py           # 适配器工厂
│   │
│   ├── agents/                   # Agent适配器
│   │   ├── __init__.py
│   │   ├── base.py              # 基础适配器
│   │   ├── openclaw_adapter.py  # OpenClaw支持
│   │   ├── geminicli_adapter.py # GeminiCLI支持
│   │   └── factory.py           # 适配器工厂
│   │
│   └── web/                      # WebUI模块
│       ├── __init__.py
│       ├── server.py            # FastAPI服务器
│       └── templates/           # 前端模板
│           └── index.html       # 主界面
│
├── agents.d/                     # Agent配置目录
│   ├── openclaw.yaml            # OpenClaw配置
│   └── geminicli.yaml           # GeminiCLI配置
│
├── scripts/                      # 脚本目录
│   └── sync_example.py          # 使用示例
│
└── tests/                        # 测试目录（待添加）
    ├── test_storage.py
    ├── test_sync.py
    └── test_agents.py
```

## 🛣️ 路线图

### v1.1 (计划中)

- [ ] 支持更多Agent适配器（Claude CLI、ChatGPT等）
- [ ] Web界面管理工具
- [ ] 增量同步优化
- [ ] 断点续传支持

### v1.2 (计划中)

- [ ] 加密存储支持
- [ ] 访问控制和权限管理
- [ ] 同步历史和统计
- [ ] API Server模式

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 📞 支持

- 📖 查看 [MEMORY_SYNC_SYSTEM_DESIGN.md](MEMORY_SYNC_SYSTEM_DESIGN.md) 了解详细设计
- 🐛 报告问题：[GitHub Issues](https://github.com/your-repo/issues)
- 💬 讨论：[GitHub Discussions](https://github.com/your-repo/discussions)

---

**版本**: 1.0.0  
**更新日期**: 2026-04-02  
**作者**: MemorySync Team
