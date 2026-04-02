# MemorySync 完整配置指南

## 📋 概述

本文档详细介绍如何配置一个完整的多设备记忆同步环境：

- **本地设备**: Windows
- **AI Agent**: GeminiCLI (Google Gemini命令行工具)
- **远程服务器**: Debian (用于存储和同步)
- **另一个AI Agent**: OpenClaw

## 🏗️ 架构设计

```
┌─────────────────────────┐
│    Windows 本地设备      │
│                         │
│  ┌─────────────────┐   │
│  │  GeminiCLI      │   │
│  └────────┬────────┘   │
│           │            │
│  ┌────────┴────────┐   │
│  │  MemorySync    │   │
│  │  WebUI        │   │
│  └────────┬────────┘   │
│           │            │
│  ┌────────┴────────┐   │
│  │  OpenClaw      │   │
│  └─────────────────┘   │
└───────────┬─────────────┘
            │
            │ 双向同步
            │ (WebDAV/SMB/NFS)
            │
┌───────────▼─────────────┐
│   Debian 远程服务器       │
│                         │
│  ┌─────────────────┐   │
│  │  共享存储       │   │
│  │  (WebDAV/SMB)   │   │
│  └─────────────────┘   │
└─────────────────────────┘
```

## 📦 第一部分：Windows本地配置

### 1.1 安装依赖

```powershell
# 安装Python依赖
pip install -e .

# 安装FastAPI和Uvicorn（WebUI需要）
pip install fastapi uvicorn

# 验证安装
python -m memory_sync.cli doctor
```

### 1.2 配置目录结构

```powershell
# 初始化系统
python -m memory_sync.cli init

# 目录结构
memorytopan/
├── data/              # 数据目录
│   ├── memories/     # 记忆存储
│   ├── checkpoints/   # 检查点
│   └── indexes/      # 索引
├── logs/             # 日志
├── agents.d/         # Agent配置
└── config.yaml      # 主配置
```

## 🤖 第二部分：配置Agent

### 2.1 GeminiCLI 配置

编辑 `agents.d/geminicli.yaml`:

```yaml
agent:
  id: "geminicli-local"
  name: "GeminiCLI (本地)"
  type: "geminicli"
  enabled: true

connection:
  # GeminiCLI的记忆存储路径
  memory_path: "C:/Users/YourUsername/.gemini/memories"
  project_id: "default"
  gemini_cli_path: "gemini"

sync:
  auto_sync: false
  sync_with_drive: false
```

**GeminiCLI特点**:
- 📝 保存对话历史
- 📁 支持多项目管理
- ☁️ 可选Google Drive同步
- 🤖 使用Gemini模型

### 2.2 OpenClaw 配置

编辑 `agents.d/openclaw.yaml`:

```yaml
agent:
  id: "openclaw-local"
  name: "OpenClaw (本地)"
  type: "openclaw"
  enabled: true

connection:
  # OpenClaw的记忆存储路径
  memory_path: "C:/Users/YourUsername/.openclaw/memories"
  conversation_file: "conversations.json"
  context_file: "context.json"
  watch_changes: true

sync:
  auto_sync: true
  include_patterns:
    - "*.json"
    - "*.md"
    - "*.txt"
  exclude_patterns:
    - "*.tmp"
    - ".cache/*"
```

**OpenClaw特点**:
- 💬 强大的对话管理
- 🧠 上下文记忆持久化
- 🔧 高度可定制
- 📊 支持统计分析

## 🖥️ 第三部分：配置远程Debian服务器

### 3.1 服务器要求

- Debian 11/12
- 2GB RAM
- 20GB 可用空间
- 静态IP或域名

### 3.2 安装必要软件

```bash
# Debian服务器上执行
sudo apt update
sudo apt install -y apache2
```

### 3.3 配置WebDAV服务

#### 方法一：Apache WebDAV（推荐）

```bash
# 安装必要模块
sudo a2enmod dav dav_fs dav_lock ssl

# 创建WebDAV目录
sudo mkdir -p /var/www/webdav/memories
sudo chown -R www-data:www-data /var/www/webdav

# 配置虚拟主机
sudo nano /etc/apache2/sites-available/webdav.conf
```

创建 `/etc/apache2/sites-available/webdav.conf`:

```apache
<VirtualHost *:443>
    ServerName your-domain.com
    ServerAdmin admin@your-domain.com

    DocumentRoot /var/www/webdav

    # SSL配置
    SSLEngine on
    SSLCertificateFile /etc/ssl/certs/your-cert.pem
    SSLCertificateKeyFile /etc/ssl/private/your-key.pem

    # WebDAV配置
    <Directory /var/www/webdav>
        DAV On
        Options Indexes
        AllowOverride None
        Require all granted

        # 认证配置（可选但推荐）
        AuthType Basic
        AuthName "WebDAV MemorySync"
        AuthUserFile /etc/apache2/.htpasswd
        Require valid-user
    </Directory>

    <Location /webdav/memories>
        DAV On
        BrowserMatch "Microsoft Data Access Internet Publishing Provider" redirect-carefully
        BrowserMatch "Microsoft-WebDAV-MiniRedir" redirect-carefully
    </Location>

    ErrorLog ${APACHE_LOG_DIR}/webdav-error.log
    CustomLog ${APACHE_LOG_DIR}/webdav-access.log combined
</VirtualHost>
```

```bash
# 启用站点
sudo a2ensite webdav.conf
sudo a2dissite 000-default.conf

# 创建认证用户
sudo htpasswd -c /etc/apache2/.htpasswd your_username
# 输入密码

# 重启Apache
sudo systemctl restart apache2
```

#### 方法二：Nginx WebDAV

```bash
# 安装Nginx和WebDAV模块
sudo apt install -y nginx nginx-extras

# 创建目录
sudo mkdir -p /var/www/webdav/memories
sudo chown -R www-data:www-data /var/www/webdav

# 配置Nginx
sudo nano /etc/nginx/sites-available/webdav
```

创建 `/etc/nginx/sites-available/webdav`:

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /etc/ssl/certs/your-cert.pem;
    ssl_certificate_key /etc/ssl/private/your-key.pem;

    root /var/www/webdav;
    autoindex on;

    location /webdav/memories {
        alias /var/www/webdav/memories;
        dav_methods PUT DELETE MKCOL COPY MOVE;
        dav_ext_methods PROPFIND OPTIONS;
        create_full_put_path on;
        dav_access user:rw group:rw all:r;

        # 认证
        auth_basic "WebDAV MemorySync";
        auth_basic_user_file /etc/nginx/.htpasswd;

        client_body_temp_path /tmp/nginx-client-bodies;
        client_max_body_size 0;
    }
}
```

```bash
# 创建认证文件
sudo apt install -y apache2-utils
sudo htpasswd -c /etc/nginx/.htpasswd your_username

# 启用配置
sudo ln -s /etc/nginx/sites-available/webdav /etc/nginx/sites-enabled/

# 重启Nginx
sudo systemctl restart nginx
```

### 3.4 配置SSL证书（Let's Encrypt）

```bash
# 安装Certbot
sudo apt install -y certbot python3-certbot-apache

# 获取免费证书
sudo certbot --apache -d your-domain.com

# 自动续期（Certbot会自动配置）
```

### 3.5 测试WebDAV连接

在Windows上测试：

```powershell
# 使用浏览器访问
https://your-domain.com/webdav/memories

# 使用WebDAV客户端（如CyberDuck）
# 协议：WebDAV (HTTPS)
# 服务器：your-domain.com
# 端口：443
# 路径：/webdav/memories
```

## ⚙️ 第四部分：配置Windows客户端

### 4.1 创建最终配置文件

编辑 `config.yaml`:

```yaml
system:
  name: "MemorySync"
  version: "1.0.0"
  data_dir: "./data"
  log_dir: "./logs"
  timezone: "Asia/Shanghai"

sync:
  default_mode: "bidirectional"
  conflict_strategy: "newest_wins"
  auto_sync_interval: 300
  verify_checksums: true
  compression: true
  parallel_transfers: 4

storage:
  local:
    enabled: true
    path: "./memories"

  remote:
    # Debian服务器 - WebDAV
    - name: "debian-webdav"
      type: "webdav"
      enabled: true
      url: "https://your-domain.com/webdav/memories"
      username: "your_username"
      password: "your_password"
      auto_connect: true

agents:
  enabled: true
  configs_dir: "./agents.d"
```

### 4.2 使用环境变量（推荐）

创建 `.env` 文件：

```bash
# .env 文件
WEBDAV_USERNAME=your_username
WEBDAV_PASSWORD=your_password

# 如果使用SMB
SMB_USERNAME=your_username
SMB_PASSWORD=your_password
SMB_DOMAIN=WORKGROUP
```

修改 `config.yaml`:

```yaml
storage:
  remote:
    - name: "debian-webdav"
      type: "webdav"
      enabled: true
      url: "https://your-domain.com/webdav/memories"
      # 使用环境变量
      username: "${WEBDAV_USERNAME}"
      password: "${WEBDAV_PASSWORD}"
      auto_connect: true
```

## 🚀 第五部分：启动和测试

### 5.1 初始化系统

```powershell
# 初始化
python -m memory_sync.cli init

# 诊断检查
python -m memory_sync.cli doctor
```

### 5.2 启动WebUI

```powershell
# 启动WebUI（默认端口8080）
python -m memory_sync.cli web --host 127.0.0.1 --port 8080

# 或指定端口
python -m memory_sync.cli web --port 3000
```

打开浏览器访问：`http://127.0.0.1:8080`

### 5.3 测试同步

#### 方式1：使用WebUI

1. 打开WebUI
2. 进入"🔄 同步"页面
3. 选择源存储：`local`
4. 选择目标存储：`debian-webdav`
5. 选择模式：`双向同步`
6. 点击"🚀 开始同步"

#### 方式2：使用CLI

```powershell
# 双向同步
python -m memory_sync.cli sync --source local --target debian-webdav --mode bidirectional

# 单向拉取（从Debian到本地）
python -m memory_sync.cli sync --source debian-webdav --mode pull

# 单向上传（从本地上传到Debian）
python -m memory_sync.cli sync --source local --target debian-webdav --mode push
```

### 5.4 创建检查点

```powershell
# 创建检查点
python -m memory_sync.cli checkpoints create --label "每日备份"

# 查看检查点
python -m memory_sync.cli checkpoints list

# 恢复到检查点
python -m memory_sync.cli checkpoints restore <checkpoint-id>
```

## 🔐 第六部分：安全配置

### 6.1 防火墙设置（Debian）

```bash
# 只允许HTTPS
sudo ufw allow 443/tcp

# 如果使用HTTP（不推荐）
# sudo ufw allow 80/tcp

# 启用防火墙
sudo ufw enable
```

### 6.2 定期备份

创建备份脚本 `scripts/backup.sh`：

```bash
#!/bin/bash
# Debian服务器上的备份脚本

BACKUP_DIR="/var/backups/webdav"
SOURCE_DIR="/var/www/webdav/memories"
DATE=$(date +%Y%m%d_%H%M%S)

# 创建备份
tar -czf $BACKUP_DIR/memories_$DATE.tar.gz $SOURCE_DIR

# 保留最近30个备份
cd $BACKUP_DIR
ls -t | tail -n +31 | xargs -r rm

# 同步到云存储（可选）
# rclone sync $BACKUP_DIR remote:backup/webdav
```

设置定时任务：

```bash
# 编辑crontab
crontab -e

# 每天凌晨2点执行备份
0 2 * * * /path/to/backup.sh
```

### 6.3 监控和日志

查看同步日志：

```powershell
# Windows上
Get-Content logs/memory-sync.log -Tail 50

# Debian上
sudo tail -f /var/log/apache2/webdav-access.log
```

## 📊 第七部分：性能优化

### 7.1 Windows端优化

在 `config.yaml` 中：

```yaml
sync:
  compression: true           # 启用压缩
  parallel_transfers: 8      # 增加并行数
  auto_sync_interval: 180    # 3分钟同步一次
```

### 7.2 Debian服务器优化

```bash
# Apache优化 - 修改 /etc/apache2/mods-available/dav.conf
sudo nano /etc/apache2/mods-available/dav.conf

# 添加以下配置
DAVMinTimeout 600
```

```apache
# Nginx优化 - 修改 /etc/nginx/nginx.conf
sudo nano /etc/nginx/nginx.conf

# 在http块中添加
client_max_body_size 0;
proxy_read_timeout 3600;
```

## 🎯 第八部分：常见问题

### Q1: WebDAV连接失败

**检查项**:
1. 服务器防火墙是否开放443端口
2. SSL证书是否有效
3. WebDAV服务是否运行
4. 认证信息是否正确

**排查命令**:
```bash
# Debian服务器上
sudo systemctl status apache2
sudo systemctl status nginx
sudo netstat -tlnp | grep :443
```

### Q2: 同步速度慢

**解决方案**:
1. 使用局域网IP而非公网域名
2. 启用压缩传输
3. 增加并行传输数
4. 考虑使用SMB（局域网）

### Q3: 冲突过多

**策略选择**:
- `newest_wins` - 保留最新修改
- `keep_both` - 保留两个版本
- `source_wins` - 源端优先

### Q4: 中文乱码

**确保**:
1. 所有文件使用UTF-8编码
2. 数据库/存储使用UTF-8
3. WebUI设置正确时区

## 📝 维护清单

- [ ] 定期检查同步日志
- [ ] 定期创建检查点
- [ ] 监控服务器磁盘空间
- [ ] 更新SSL证书
- [ ] 备份重要数据
- [ ] 测试恢复流程

## 🎉 总结

完成以上配置后，你将拥有：

✅ **本地Windows设备** - 运行MemorySync WebUI
✅ **GeminiCLI集成** - AI对话记忆同步
✅ **OpenClaw集成** - 强大的Agent记忆管理
✅ **远程Debian服务器** - 安全的云端存储
✅ **双向同步** - 本地和云端自动同步
✅ **时间节点** - 记忆快照和恢复
✅ **多时区支持** - 正确显示各地时间

现在可以开始使用MemorySync了！

**项目地址**: https://github.com/w00c00/memorytopan
