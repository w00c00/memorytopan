#!/bin/bash
# ===========================================
# MemorySync - Debian服务器WebDAV安装脚本
# ===========================================

set -e  # 遇到错误立即退出

echo "=========================================="
echo "  MemorySync - WebDAV服务器安装向导"
echo "=========================================="
echo ""

# 检查是否为root用户
if [ "$EUID" -ne 0 ]; then
    echo "❌ 请使用sudo或以root用户运行此脚本"
    exit 1
fi

# 获取用户信息
read -p "请输入WebDAV用户名: " WEBDAV_USER
read -sp "请输入WebDAV密码: " WEBDAV_PASS
echo ""

# 更新系统
echo "📦 正在更新系统..."
apt update && apt upgrade -y

# 安装Apache2
echo "🔧 正在安装Apache2..."
apt install -y apache2

# 启用必要的模块
echo "⚙️ 正在启用WebDAV模块..."
a2enmod dav dav_fs dav_lock ssl rewrite headers

# 创建WebDAV目录
echo "📁 正在创建WebDAV目录..."
mkdir -p /var/www/webdav/memories
chown -R www-data:www-data /var/www/webdav
chmod -R 755 /var/www/webdav

# 配置Apache虚拟主机
echo "🌐 正在配置Apache虚拟主机..."
cat > /etc/apache2/sites-available/webdav.conf << 'EOF'
<VirtualHost *:80>
    ServerName localhost
    DocumentRoot /var/www/webdav

    <Directory /var/www/webdav>
        Options Indexes
        AllowOverride None
        Require all granted
    </Directory>

    ErrorLog ${APACHE_LOG_DIR}/webdav-error.log
    CustomLog ${APACHE_LOG_DIR}/webdav-access.log combined
</VirtualHost>

<VirtualHost *:443>
    ServerName localhost
    DocumentRoot /var/www/webdav

    SSLEngine on
    SSLCertificateFile /etc/ssl/certs/ssl-cert-snakeoil.pem
    SSLCertificateKeyFile /etc/ssl/private/ssl-cert-snakeoil.key

    <Directory /var/www/webdav>
        DAV On
        Options Indexes
        AllowOverride None
        Require all granted

        # 认证配置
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
EOF

# 创建密码文件
echo "🔐 正在创建认证用户..."
htpasswd -bc /etc/apache2/.htpasswd $WEBDAV_USER $WEBDAV_PASS

# 禁用默认站点，启用WebDAV站点
echo "🔄 正在配置站点..."
a2dissite 000-default.conf
a2ensite webdav.conf

# 设置目录权限
echo "📝 正在设置权限..."
chown -R www-data:www-data /var/www/webdav
chmod -R 755 /var/www/webdav

# 重启Apache
echo "🚀 正在启动Apache..."
systemctl restart apache2
systemctl enable apache2

# 配置防火墙
echo "🛡️ 正在配置防火墙..."
apt install -y ufw
ufw allow 22/tcp    # SSH
ufw allow 80/tcp    # HTTP
ufw allow 443/tcp   # HTTPS
ufw --force enable

# 获取服务器IP
SERVER_IP=$(hostname -I | awk '{print $1}')

echo ""
echo "=========================================="
echo "  ✅ 安装完成！"
echo "=========================================="
echo ""
echo "📋 服务器信息:"
echo "   服务器IP: $SERVER_IP"
echo "   WebDAV URL: http://$SERVER_IP/webdav/memories"
echo "   用户名: $WEBDAV_USER"
echo ""
echo "⚠️  重要提醒:"
echo "   1. 当前使用自签名证书（仅供测试）"
echo "   2. 生产环境请配置Let's Encrypt证书"
echo "   3. 请将上面的密码记录在安全的地方"
echo ""
echo "🔧 常用命令:"
echo "   查看状态: systemctl status apache2"
echo "   查看日志: tail -f /var/log/apache2/webdav-access.log"
echo "   重启服务: systemctl restart apache2"
echo ""
echo "📖 完整配置指南请查看: SETUP_GUIDE.md"
echo ""

# 可选：安装Let's Encrypt
read -p "是否安装Let's Encrypt免费SSL证书？(y/N): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🔒 正在安装Let's Encrypt..."
    apt install -y certbot python3-certbot-apache
    read -p "请输入您的域名（如 example.com）: " DOMAIN
    certbot --apache -d $DOMAIN
    echo "✅ Let's Encrypt证书已安装"
fi

echo ""
echo "🎉 所有配置完成！"
