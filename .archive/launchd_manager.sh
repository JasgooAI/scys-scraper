#!/bin/bash
# 生财有术抓取系统 - launchd 定时任务管理脚本

PLIST_NAME="com.scys.collector"
PLIST_SOURCE="/Users/a1/Desktop/生财精华帖+风向标/.archive/.system/config/${PLIST_NAME}.plist"
PLIST_TARGET="$HOME/Library/LaunchAgents/${PLIST_NAME}.plist"

show_help() {
    echo ""
    echo "生财有术抓取系统 - 定时任务管理"
    echo "================================"
    echo ""
    echo "用法: ./launchd_manager.sh [命令]"
    echo ""
    echo "命令:"
    echo "  install   - 安装并启用定时任务（每天 8:00 执行）"
    echo "  uninstall - 卸载定时任务"
    echo "  start     - 启动定时任务"
    echo "  stop      - 停止定时任务"
    echo "  status    - 查看任务状态"
    echo "  run       - 立即执行一次（测试用）"
    echo "  logs      - 查看最近日志"
    echo ""
}

install_task() {
    echo "📦 安装定时任务..."

    # 确保目标目录存在
    mkdir -p "$HOME/Library/LaunchAgents"

    # 如果已存在，先卸载
    if [ -f "$PLIST_TARGET" ]; then
        echo "  发现已有配置，先卸载..."
        launchctl unload "$PLIST_TARGET" 2>/dev/null
    fi

    # 复制 plist 文件
    cp "$PLIST_SOURCE" "$PLIST_TARGET"

    # 设置权限
    chmod 644 "$PLIST_TARGET"

    # 加载任务
    launchctl load "$PLIST_TARGET"

    echo "✅ 定时任务已安装"
    echo "   执行时间: 每天 08:00"
    echo "   配置文件: $PLIST_TARGET"
    echo ""
    echo "💡 提示: 使用 './launchd_manager.sh run' 可立即测试执行"
}

uninstall_task() {
    echo "🗑️ 卸载定时任务..."

    if [ -f "$PLIST_TARGET" ]; then
        launchctl unload "$PLIST_TARGET" 2>/dev/null
        rm "$PLIST_TARGET"
        echo "✅ 定时任务已卸载"
    else
        echo "⚠️ 未找到已安装的任务"
    fi
}

start_task() {
    echo "▶️ 启动定时任务..."

    if [ -f "$PLIST_TARGET" ]; then
        launchctl load "$PLIST_TARGET"
        echo "✅ 任务已启动"
    else
        echo "❌ 任务未安装，请先运行 install"
    fi
}

stop_task() {
    echo "⏹️ 停止定时任务..."

    if [ -f "$PLIST_TARGET" ]; then
        launchctl unload "$PLIST_TARGET"
        echo "✅ 任务已停止"
    else
        echo "⚠️ 未找到已安装的任务"
    fi
}

show_status() {
    echo "📊 定时任务状态"
    echo "================"
    echo ""

    if [ -f "$PLIST_TARGET" ]; then
        echo "配置文件: ✅ 已安装"
        echo "路径: $PLIST_TARGET"
        echo ""

        # 检查是否在运行
        if launchctl list | grep -q "$PLIST_NAME"; then
            echo "运行状态: ✅ 已加载"
            launchctl list | grep "$PLIST_NAME"
        else
            echo "运行状态: ⏸️ 未加载"
        fi
    else
        echo "配置文件: ❌ 未安装"
        echo ""
        echo "💡 运行 './launchd_manager.sh install' 安装"
    fi
    echo ""
}

run_now() {
    echo "🚀 立即执行抓取任务..."
    echo ""

    cd /Users/a1/Desktop/生财精华帖+风向标/.archive
    source .venv/bin/activate
    python src/main.py
}

show_logs() {
    LOG_DIR="/Users/a1/Desktop/生财精华帖+风向标/.archive/.system/logs"

    echo "📋 最近日志"
    echo "==========="
    echo ""

    # 显示 launchd 日志
    if [ -f "$LOG_DIR/launchd.log" ]; then
        echo "--- launchd.log (最后 20 行) ---"
        tail -20 "$LOG_DIR/launchd.log"
        echo ""
    fi

    # 显示错误日志
    if [ -f "$LOG_DIR/launchd.error.log" ]; then
        if [ -s "$LOG_DIR/launchd.error.log" ]; then
            echo "--- launchd.error.log ---"
            tail -10 "$LOG_DIR/launchd.error.log"
            echo ""
        fi
    fi

    # 显示今天的应用日志
    TODAY=$(date +%Y-%m-%d)
    if [ -f "$LOG_DIR/$TODAY.log" ]; then
        echo "--- $TODAY.log (最后 30 行) ---"
        tail -30 "$LOG_DIR/$TODAY.log"
    fi
}

# 主逻辑
case "$1" in
    install)
        install_task
        ;;
    uninstall)
        uninstall_task
        ;;
    start)
        start_task
        ;;
    stop)
        stop_task
        ;;
    status)
        show_status
        ;;
    run)
        run_now
        ;;
    logs)
        show_logs
        ;;
    *)
        show_help
        ;;
esac
