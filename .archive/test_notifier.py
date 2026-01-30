#!/usr/bin/env python3
"""通知系统测试脚本"""
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.notifier import (
    notify_system,
    notify_feishu,
    notify_completion,
    notify_error
)
from utils.config import config


def test_notification_system():
    """测试通知系统"""
    print("\n" + "=" * 60)
    print("🧪 通知系统测试")
    print("=" * 60 + "\n")

    # 测试数据
    test_essence_titles = [
        "如何通过小红书月入过万的完整方法论",
        "AI工具提升工作效率10倍的实战技巧",
        "2026年最值得关注的副业赛道"
    ]
    test_opportunity_titles = [
        "抖音本地生活0门槛机会",
        "闲鱼无货源新玩法"
    ]

    # 测试 1: 系统通知
    print("-" * 40)
    print("测试 1: macOS 系统通知")
    print("-" * 40)

    notify_system("生财有术测试", "这是一条测试通知", sound=True)
    print("✅ 系统通知已发送（请查看系统通知中心）")

    # 测试 2: 飞书 Webhook
    print("\n" + "-" * 40)
    print("测试 2: 飞书 Webhook 卡片消息")
    print("-" * 40)

    webhook_url = config.feishu_webhook
    if webhook_url:
        print(f"📡 Webhook: {webhook_url[:50]}...")

        success = notify_feishu(
            essence_count=len(test_essence_titles),
            opportunity_count=len(test_opportunity_titles),
            essence_titles=test_essence_titles,
            opportunity_titles=test_opportunity_titles
        )

        if success:
            print("✅ 飞书通知发送成功（请查看飞书群）")
        else:
            print("❌ 飞书通知发送失败")
    else:
        print("⚠️ 未配置飞书 Webhook，跳过测试")

    # 测试 3: 完成通知（综合）
    print("\n" + "-" * 40)
    print("测试 3: 完成通知（系统+飞书）")
    print("-" * 40)

    notify_completion(
        essence_count=len(test_essence_titles),
        opportunity_count=len(test_opportunity_titles),
        essence_titles=test_essence_titles,
        opportunity_titles=test_opportunity_titles
    )
    print("✅ 完成通知已发送")

    # 测试 4: 错误通知
    print("\n" + "-" * 40)
    print("测试 4: 错误通知")
    print("-" * 40)

    notify_error("这是一条测试错误通知")
    print("✅ 错误通知已发送")

    print("\n" + "=" * 60)
    print("✅ 通知系统测试完成")
    print("=" * 60 + "\n")

    return True


if __name__ == '__main__':
    try:
        success = test_notification_system()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
