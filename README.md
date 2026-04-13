# Clash Config Sync Service

一个轻量级的 Python 服务，将本地 Clash YAML 配置文件作为远程订阅 URL 提供给 Clash 客户端。更新本地配置文件后，Clash 客户端只需刷新订阅即可获取最新配置。

**✨ 新功能：机器间配置同步** - 有源配置的机器可以自动推送配置到其他运行此服务的机器。

**✨ 自动监听文件变化** - 启用 `--watch` 后，检测到配置文件变化时自动推送，无需手动操作。

## 架构

```
┌─────────────┐                    ┌─────────────┐
│   机器 B     │                    │   机器 A     │
│  (源机器)    │                    │  (目标机器)   │
│              │   POST /receive    │              │
│  data.yaml   │ ────────────────►  │  config.yaml │
│              │    /config         │   (保存)      │
│              │                    │              │
│  启动参数:    │                    │  订阅:        │
│  --sync      │                    │  /subscribe  │
│  --watch     │                    │              │
│  (监听变化)   │                    │              │
└─────────────┘                    └─────────────┘
```

- **机器B**：有原始配置文件，启动时自动推送配置到机器A
- **机器A**：无原始文件，接收配置并保存，然后提供订阅服务

## 快速开始

### 1. 安装

```bash
# 创建 conda 环境
conda env create -f environment.yml

# 激活环境
conda activate clash-config-sync-service
```

### 2. 配置

```bash
# 复制配置模板
cp config/settings.example.yml config/settings.yml

# 编辑配置
vim config/settings.yml
```

### 3. 启动

```bash
# 普通模式（提供订阅服务）
python run.py

# 自动同步模式（启动时推送配置到目标机器）
python run.py --sync

# 自动同步 + 监听文件变化（配置文件修改后自动推送）
python run.py --sync --watch
```

## 配置说明

编辑 `config/settings.yml`：

### 机器B（有源配置文件）

```yaml
HOST: "0.0.0.0"
PORT: 22122
CLASH_CONFIG_PATH: "/path/to/your/clash/config.yaml"
LOCAL_CONFIG_PATH: ""
REMOTE_TARGETS:
  - "http://192.168.1.100:22122"
```

### 机器A（接收配置）

```yaml
HOST: "0.0.0.0"
PORT: 22122
CLASH_CONFIG_PATH: ""
LOCAL_CONFIG_PATH: "/path/to/save/config.yaml"
REMOTE_TARGETS: []
```

## 使用方式

### 启动服务

```bash
# 普通模式
python run.py

# 自动同步模式
python run.py --sync

# 自动同步 + 监听文件变化
python run.py --sync --watch
```

### 手动推送配置

```bash
# 推送到 settings.yml 中配置的目标
python sync_client.py --settings

# 推送到指定目标
python sync_client.py --targets http://192.168.1.100:22122 --config /path/to/config.yaml
```

### API 接口

| 接口 | 方法 | 说明 |
|---|---|---|
| `/subscribe` | GET | 返回 Clash 配置（订阅） |
| `/health` | GET | 健康检查 |
| `/receive_config` | POST | 接收远程配置并保存 |

### 添加订阅

在 Clash 客户端中添加订阅：

```
http://<你的IP>:22122/subscribe
```

## 项目结构

```
clash_config_sync_service/
├── app/
│   ├── __init__.py
│   └── main.py          # Flask 主应用
├── config/
│   ├── settings.example.yml  # 配置模板
│   └── settings.yml          # 实际配置（需自行创建）
├── run.py               # 启动脚本
├── sync_client.py       # 配置推送客户端
├── file_watcher.py      # 文件变化监听模块
├── environment.yml      # Conda 环境配置
├── DEPLOY.md           # 部署指南（macOS + Linux）
└── README.md
```

## 部署

- **macOS**：使用 LaunchAgent（开机自启）
- **Linux**：使用 systemd（开机自启）

详见 [DEPLOY.md](DEPLOY.md)

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件
