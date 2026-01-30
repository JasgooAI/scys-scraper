"""数据模型基类 - 生财有术抓取系统"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Article:
    """精华帖数据类"""
    url: str
    title: str
    author: str
    content: str = ""
    summary: str = ""  # AI 速读摘要（来自网站）
    published_at: Optional[str] = None
    tags: list[str] = None  # 文章标签

    # 飞书文档相关
    feishu_url: Optional[str] = None
    feishu_title: Optional[str] = None
    feishu_content: Optional[str] = None

    # AI 处理后填充
    keywords: Optional[str] = None  # AI 提取的关键词
    ai_summary: Optional[str] = None  # AI 生成的摘要

    def __post_init__(self):
        if self.tags is None:
            self.tags = []

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'url': self.url,
            'title': self.title,
            'author': self.author,
            'content': self.content,
            'summary': self.ai_summary or self.summary,
            'published_at': self.published_at,
            'tags': ','.join(self.tags) if self.tags else '',
            'keywords': self.keywords,
            'feishu_url': self.feishu_url,
            'feishu_title': self.feishu_title,
        }


@dataclass
class Opportunity:
    """风向标（中标）数据类"""
    url: str
    title: str  # 使用内容前50字作为标题
    author: str
    content: str = ""
    summary: str = ""  # 智能提炼（来自网站）
    published_at: Optional[str] = None
    tags: list[str] = None
    category: Optional[str] = None  # 分类：AI、出海、IP等
    external_url: Optional[str] = None  # 外部链接
    images: list[str] = None  # 图片列表

    # AI 处理后填充
    keywords: Optional[str] = None
    ai_summary: Optional[str] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.images is None:
            self.images = []

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'url': self.url,
            'title': self.title,
            'author': self.author,
            'content': self.content,
            'summary': self.ai_summary or self.summary,
            'published_at': self.published_at,
            'tags': ','.join(self.tags) if self.tags else '',
            'category': self.category,
            'keywords': self.keywords,
            'external_url': self.external_url,
        }


def parse_relative_time(text: str) -> Optional[datetime]:
    """
    解析相对时间：
    - "23小时前" -> 23 hours ago
    - "1天前" -> 1 day ago
    - "2026-01-29 00:30" -> exact datetime
    """
    import re
    from datetime import timedelta

    text = text.strip()
    now = datetime.now()

    # 匹配 "X小时前"
    match = re.match(r'(\d+)\s*小时前', text)
    if match:
        hours = int(match.group(1))
        return now - timedelta(hours=hours)

    # 匹配 "X天前"
    match = re.match(r'(\d+)\s*天前', text)
    if match:
        days = int(match.group(1))
        return now - timedelta(days=days)

    # 匹配 "X分钟前"
    match = re.match(r'(\d+)\s*分钟前', text)
    if match:
        minutes = int(match.group(1))
        return now - timedelta(minutes=minutes)

    # 匹配 "刚刚"
    if '刚刚' in text:
        return now

    # 匹配完整日期时间 "2026-01-29 00:30"
    try:
        return datetime.strptime(text, '%Y-%m-%d %H:%M')
    except ValueError:
        pass

    # 匹配日期 "2026-01-29"
    try:
        return datetime.strptime(text, '%Y-%m-%d')
    except ValueError:
        pass

    return None


def is_within_hours(publish_time: datetime, hours: int = 24) -> bool:
    """检查是否在指定小时数内"""
    if not publish_time:
        return False
    now = datetime.now()
    delta = now - publish_time
    return delta.total_seconds() < hours * 60 * 60
