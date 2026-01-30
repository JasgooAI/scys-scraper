"""通知模块 - 系统通知 + 飞书 Webhook"""
import json
import subprocess
import sys
import requests
from datetime import datetime
from typing import Optional

from .config import config
from .logger import logger


def notify_system(title: str, message: str, sound: bool = True) -> None:
    """发送系统通知（macOS）"""
    if sys.platform != 'darwin':
        logger.info(f"[通知] {title}: {message}")
        return

    try:
        script = f'display notification "{message}" with title "{title}"'
        if sound:
            script += ' sound name "default"'

        subprocess.run(
            ['osascript', '-e', script],
            capture_output=True,
            text=True
        )
        logger.debug(f"系统通知已发送: {title}")
    except Exception as e:
        logger.debug(f"系统通知失败: {e}")


def notify_feishu(
    essence_count: int,
    opportunity_count: int,
    essence_titles: list[str] = None,
    opportunity_titles: list[str] = None,
    date: str = None
) -> bool:
    """发送飞书 Webhook 卡片消息"""
    webhook_url = config.feishu_webhook
    if not webhook_url:
        logger.warning("未配置飞书 Webhook")
        return False

    date = date or datetime.now().strftime('%Y-%m-%d')
    essence_titles = essence_titles or []
    opportunity_titles = opportunity_titles or []

    # 构建精华帖列表
    essence_list = ""
    for title in essence_titles[:10]:  # 最多显示10条
        essence_list += f"\n• {title[:50]}{'...' if len(title) > 50 else ''}"

    # 构建风向标列表
    opportunity_list = ""
    for title in opportunity_titles[:10]:
        opportunity_list += f"\n• {title[:50]}{'...' if len(title) > 50 else ''}"

    # 飞书卡片消息
    card = {
        "msg_type": "interactive",
        "card": {
            "config": {
                "wide_screen_mode": True
            },
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": f"📢 生财有术每日更新 - {date}"
                },
                "template": "blue"
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**今日新增内容**\n\n📚 精华帖: **{essence_count}** 篇\n🎯 风向标: **{opportunity_count}** 条"
                    }
                }
            ]
        }
    }

    # 添加精华帖标题列表
    if essence_list:
        card["card"]["elements"].append({"tag": "hr"})
        card["card"]["elements"].append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**精华帖标题**{essence_list}"
            }
        })

    # 添加风向标标题列表
    if opportunity_list:
        card["card"]["elements"].append({"tag": "hr"})
        card["card"]["elements"].append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**风向标标题**{opportunity_list}"
            }
        })

    # 添加查看按钮
    obsidian_url = f"obsidian://open?vault=生财精华帖%2B风向标&file=每日汇总%2F{date}"
    card["card"]["elements"].append({
        "tag": "action",
        "actions": [
            {
                "tag": "button",
                "text": {
                    "tag": "plain_text",
                    "content": "📖 查看每日汇总"
                },
                "type": "primary",
                "url": obsidian_url
            }
        ]
    })

    try:
        response = requests.post(
            webhook_url,
            json=card,
            timeout=10
        )
        response.raise_for_status()
        result = response.json()

        if result.get("code") == 0 or result.get("StatusCode") == 0:
            logger.info("飞书通知发送成功")
            return True
        else:
            logger.warning(f"飞书通知返回错误: {result}")
            return False

    except Exception as e:
        logger.error(f"飞书通知发送失败: {e}")
        return False


def notify_completion(
    essence_count: int,
    opportunity_count: int,
    essence_titles: list[str] = None,
    opportunity_titles: list[str] = None
) -> None:
    """发送收集完成通知（系统+飞书）"""
    total = essence_count + opportunity_count

    # 系统通知
    if total > 0:
        notify_system(
            "生财有术更新",
            f"新增 {essence_count} 篇精华帖，{opportunity_count} 条风向标"
        )
    else:
        notify_system(
            "生财有术更新",
            "暂无新内容"
        )

    # 飞书通知（仅在有新内容时发送）
    if total > 0 and config.get('notification.feishu.enabled', True):
        notify_feishu(essence_count, opportunity_count, essence_titles, opportunity_titles)


def notify_error(error_msg: str) -> None:
    """发送错误通知"""
    notify_system("生财有术抓取错误", error_msg, sound=True)


def notify_login_required() -> None:
    """发送需要重新登录的通知"""
    notify_system(
        "生财有术登录失效",
        "请运行 python main.py --login 重新扫码登录",
        sound=True
    )
