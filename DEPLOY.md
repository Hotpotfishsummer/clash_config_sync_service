# Clash Config Sync Service 部署指南

本文档说明如何在 macOS 和 Linux 上部署 Clash Config Sync Service，并配置为后台服务和开机自启。

---

# macOS 部署指南（LaunchAgent）

> **当前环境信息：**
> - Conda 路径：`/opt/homebrew/Caskroom/miniconda/base/bin/conda`
> - Python 环境路径：`/opt/homebrew/Caskroom/miniconda/base/envs/clash-config-sync-service/bin/python`
> - 项目路径：`/Users/hotpotfish/Documents/code/clash_config_sync_service`

## 一键安装

在项目目录下运行：

```bash
cd /Users/hotpotfish/Documents/code/clash_config_sync_service
./setup-launchagent.sh
```

脚本会自动：
- 创建日志目录
- 复制 plist 配置文件到 `~/Library/LaunchAgents/`
- 加载并启动服务
- 验证服务是否正常运行

## 手动安装

```bash
# 创建日志目录
mkdir -p /Users/hotpotfish/Documents/code/clash_config_sync_service/logs

# 复制 plist 配置文件
cp com.clashconfigsync.plist ~/Library/LaunchAgents/com.clashconfigsync.plist
chmod 644 ~/Library/LaunchAgents/com.clashconfigsync.plist

# 加载并启动服务
launchctl load ~/Library/LaunchAgents/com.clashconfigsync.plist
```

## 管理服务

```bash
# 停止服务
launchctl unload ~/Library/LaunchAgents/com.clashconfigsync.plist

# 重新启动服务
launchctl stop com.clashconfigsync
launchctl start com.clashconfigsync

# 查看服务状态
launchctl list | grep clashconfigsync

# 卸载（取消开机自启）
launchctl unload ~/Library/LaunchAgents/com.clashconfigsync.plist
rm ~/Library/LaunchAgents/com.clashconfigsync.plist
```

## 验证服务

```bash
curl -s http://127.0.0.1:22122/health
```

正常响应：

```json
{
    "status": "ok",
    "config_path": "/path/to/config.yaml",
    "config_exists": true
}
```

## 常见问题

### 服务无法启动

检查日志文件：
```bash
cat /Users/hotpotfish/Documents/code/clash_config_sync_service/logs/error.log
```

### LaunchAgent 不生效

- 检查 plist 文件 XML 格式是否正确
- 确保文件权限正确：`chmod 644 ~/Library/LaunchAgents/com.clashconfigsync.plist`
- 重启电脑后再次检查

---

# Linux 部署指南（systemd）

## 环境准备

### 1. 安装 Miniconda

```bash
# 下载并安装
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh
source ~/.bashrc
```

### 2. 创建 Conda 环境

```bash
cd /path/to/clash_config_sync_service
conda env create -f environment.yml
```

### 3. 获取 Python 路径

```bash
which python
# 输出类似：/home/user/miniconda3/envs/clash-config-sync-service/bin/python
```

## 配置文件设置

编辑 `config/settings.yml`：

### 机器B（有源配置文件）

```yaml
HOST: "0.0.0.0"
PORT: 22122
DEBUG: false
CLASH_CONFIG_PATH: "/home/user/.config/mihomo/profiles/data.yaml"
LOCAL_CONFIG_PATH: ""
REMOTE_TARGETS:
  - "http://192.168.1.100:22122"
```

### 机器A（无源配置文件，接收同步）

```yaml
HOST: "0.0.0.0"
PORT: 22122
DEBUG: false
CLASH_CONFIG_PATH: ""
LOCAL_CONFIG_PATH: "/home/user/.config/clash-sync/config.yaml"
REMOTE_TARGETS: []
```

## 创建 systemd 服务

### 1. 创建服务文件

```bash
sudo nano /etc/systemd/system/clash-config-sync.service
```

粘贴以下内容（**根据实际路径修改**）：

```ini
[Unit]
Description=Clash Config Sync Service
After=network.target

[Service]
Type=simple
User=your_username
Group=your_username
WorkingDirectory=/path/to/clash_config_sync_service

# 使用 conda 环境的 Python 绝对路径
ExecStart=/home/user/miniconda3/envs/clash-config-sync-service/bin/python /path/to/clash_config_sync_service/run.py

# 如果需要开机自动同步 + 监听文件变化，添加 --sync --watch 参数
# ExecStart=/home/user/miniconda3/envs/clash-config-sync-service/bin/python /path/to/clash_config_sync_service/run.py --sync --watch

Restart=on-failure
RestartSec=10

# 日志输出
StandardOutput=append:/path/to/clash_config_sync_service/logs/service.log
StandardError=append:/path/to/clash_config_sync_service/logs/error.log

Environment="PATH=/home/user/miniconda3/envs/clash-config-sync-service/bin:/usr/local/bin:/usr/bin:/bin"

[Install]
WantedBy=multi-user.target
```

> **重要：** 将 `your_username`、路径替换为实际值。

### 2. 创建日志目录

```bash
mkdir -p /path/to/clash_config_sync_service/logs
```

### 3. 启动服务

```bash
# 重新加载 systemd 配置
sudo systemctl daemon-reload

# 启用开机自启
sudo systemctl enable clash-config-sync

# 启动服务
sudo systemctl start clash-config-sync

# 查看服务状态
sudo systemctl status clash-config-sync
```

## 管理服务

```bash
# 停止服务
sudo systemctl stop clash-config-sync

# 重启服务
sudo systemctl restart clash-config-sync

# 查看日志
sudo journalctl -u clash-config-sync -f

# 禁用开机自启
sudo systemctl disable clash-config-sync
```

## 防火墙配置

```bash
# firewalld (CentOS/RHEL/Fedora)
sudo firewall-cmd --permanent --add-port=22122/tcp
sudo firewall-cmd --reload

# ufw (Ubuntu/Debian)
sudo ufw allow 22122/tcp
```

## 验证服务

```bash
curl -s http://127.0.0.1:22122/health | python -m json.tool
```

## 常见问题

### 服务无法启动

```bash
# 查看 systemd 日志
sudo journalctl -u clash-config-sync -n 50

# 查看文件日志
cat /path/to/clash_config_sync_service/logs/error.log
```

### 权限问题

```bash
chown -R your_username:your_username /path/to/clash_config_sync_service/logs
```

### Conda 环境找不到

在 systemd 服务文件中使用 **Python 的绝对路径**，不要依赖环境变量。

### 远程机器无法访问

- 检查防火墙是否开放端口
- 检查 `settings.yml` 中 `HOST` 是否设置为 `0.0.0.0`
- 测试网络连通性：`curl -v http://目标IP:22122/health`
