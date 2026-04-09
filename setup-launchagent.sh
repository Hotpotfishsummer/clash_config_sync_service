#!/bin/bash
# Clash Config Sync Service - 一键安装开机自启脚本

set -e

# 获取脚本所在目录（而非当前工作目录）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

PLIST_NAME="com.clashconfigsync"
PLIST_SOURCE="${SCRIPT_DIR}/${PLIST_NAME}.plist"
PLIST_DEST="$HOME/Library/LaunchAgents/${PLIST_NAME}.plist"
LOGS_DIR="${SCRIPT_DIR}/logs"

echo "=========================================="
echo "  Clash Config Sync Service - 安装脚本"
echo "=========================================="

# 检查 plist 文件是否存在
if [ ! -f "$PLIST_SOURCE" ]; then
    echo "❌ 错误：找不到 ${PLIST_SOURCE}"
    exit 1
fi

# 创建日志目录
echo "📁 创建日志目录: ${LOGS_DIR}"
mkdir -p "$LOGS_DIR"

# 复制 plist 到 LaunchAgents
echo "📋 复制配置文件到: ${PLIST_DEST}"
cp "$PLIST_SOURCE" "$PLIST_DEST"
chmod 644 "$PLIST_DEST"

# 卸载已存在的服务（如果有）
if launchctl list | grep -q "$PLIST_NAME"; then
    echo "🔄 检测到旧服务，正在卸载..."
    launchctl unload "$PLIST_DEST" 2>/dev/null || true
fi

# 加载服务
echo "🚀 加载并启动服务..."
launchctl load "$PLIST_DEST"

# 等待服务启动
sleep 2

# 验证服务
echo "🔍 验证服务状态..."
if curl -s http://127.0.0.1:22122/health | grep -q '"status"'; then
    echo "✅ 服务启动成功！"
    echo ""
    echo "📌 订阅链接: http://127.0.0.1:22122/subscribe"
    echo "📌 健康检查: http://127.0.0.1:22122/health"
    echo ""
    echo "管理服务命令:"
    echo "  停止服务: launchctl unload ${PLIST_DEST}"
    echo "  启动服务: launchctl load ${PLIST_DEST}"
    echo "  查看状态: launchctl list | grep ${PLIST_NAME}"
    echo "  查看日志: tail -f ${LOGS_DIR}/service.log"
else
    echo "⚠️  服务可能未正常启动，请检查日志:"
    echo "  cat ${LOGS_DIR}/error.log"
fi
