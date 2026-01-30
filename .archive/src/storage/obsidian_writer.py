"""Obsidian 文件生成模块 - 生财有术抓取系统"""
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from fetchers.base import Article, Opportunity
from utils.config import config
from utils.logger import logger


class ObsidianWriter:
    """Obsidian Markdown 文件生成器"""

    def __init__(self):
        self.paths = config.output_paths
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """确保输出目录存在"""
        for path in self.paths.values():
            if isinstance(path, Path):
                path.mkdir(parents=True, exist_ok=True)

    def _sanitize_filename(self, title: str, max_length: int = 80) -> str:
        """清理文件名: 移除特殊字符、emoji、多余空格"""
        # 移除 emoji
        clean = re.sub(r'[\U00010000-\U0010ffff\u2600-\u26FF\u2700-\u27BF]', '', title)
        # 移除不允许的文件名字符
        clean = re.sub(r'[<>:"/\\|?*\[\]#^]', '', clean)
        # 移除多余空格
        clean = re.sub(r'\s+', ' ', clean).strip()
        # 截断
        if len(clean) > max_length:
            clean = clean[:max_length].strip()
        return clean or 'untitled'

    def _format_tags(self, tags: list[str]) -> str:
        """格式化标签为 YAML 列表"""
        if not tags:
            return ""
        lines = [f"  - {tag}" for tag in tags if tag]
        return '\ntags:\n' + '\n'.join(lines)

    def _format_tags_inline(self, tags: list[str]) -> str:
        """格式化标签为行内格式"""
        if not tags:
            return ""
        return ' '.join([f"#{tag}" for tag in tags if tag])

    def write_article(self, article: Article) -> Optional[str]:
        """写入精华帖"""
        try:
            today = datetime.now()
            month_dir = self.paths['essence'] / today.strftime('%Y-%m')
            month_dir.mkdir(parents=True, exist_ok=True)

            # 生成文件名
            title_part = self._sanitize_filename(article.title)
            filename = f"{title_part}.md"
            file_path = month_dir / filename

            # 处理文件名冲突
            counter = 1
            while file_path.exists():
                filename = f"{title_part}-{counter}.md"
                file_path = month_dir / filename
                counter += 1

            # 生成标签 YAML
            tags_yaml = self._format_tags(article.tags)

            # 生成关键词标签
            keywords_tags = ""
            if article.keywords:
                keywords = [kw.strip() for kw in article.keywords.split(',') if kw.strip()]
                keywords_tags = ' '.join([f"#{kw}" for kw in keywords])

            # 摘要
            summary = article.ai_summary or article.summary or ""

            # 飞书文档部分
            feishu_section = ""
            if article.feishu_url:
                feishu_section = f"""
## 飞书文档

**文档链接**: [{article.feishu_title or '查看文档'}]({article.feishu_url})
"""
                if article.feishu_content:
                    feishu_section += f"""
### 文档内容

{article.feishu_content}
"""

            # 关键词字符串
            keywords_str = article.keywords or ""

            content = f"""---
title: "{article.title}"
author: "{article.author}"
url: "{article.url}"
source: 生财有术-精华帖
date: {today.strftime('%Y-%m-%d')}
published_at: "{article.published_at or ''}"
keywords: "{keywords_str}"
insight: ""{tags_yaml}
---

# {article.title}

**作者**: {article.author}
**发布时间**: {article.published_at or '未知'}
**原文链接**: [查看原文]({article.url})

## AI 摘要

> {summary}

## 关键词

{keywords_tags}

---

## 正文

{article.content}
{feishu_section}
---

## 标签

{self._format_tags_inline(article.tags)}

---

- [ ] 加入精选

## 启发笔记

[在此添加您的思考和笔记...]
"""
            file_path.write_text(content, encoding='utf-8')
            logger.debug(f"写入精华帖: {file_path}")

            return str(file_path.relative_to(config.base_path))

        except Exception as e:
            logger.error(f"写入精华帖失败 {article.title}: {e}")
            return None

    def write_opportunity(self, opportunity: Opportunity) -> Optional[str]:
        """写入风向标"""
        try:
            today = datetime.now()
            month_dir = self.paths['opportunity'] / today.strftime('%Y-%m')
            month_dir.mkdir(parents=True, exist_ok=True)

            # 生成文件名
            title_part = self._sanitize_filename(opportunity.title)
            filename = f"{title_part}.md"
            file_path = month_dir / filename

            # 处理文件名冲突
            counter = 1
            while file_path.exists():
                filename = f"{title_part}-{counter}.md"
                file_path = month_dir / filename
                counter += 1

            # 生成标签 YAML
            tags_yaml = self._format_tags(opportunity.tags)

            # 生成关键词标签
            keywords_tags = ""
            if opportunity.keywords:
                keywords = [kw.strip() for kw in opportunity.keywords.split(',') if kw.strip()]
                keywords_tags = ' '.join([f"#{kw}" for kw in keywords])

            # 摘要
            summary = opportunity.ai_summary or opportunity.summary or ""

            # 外部链接
            external_section = ""
            if opportunity.external_url:
                external_section = f"\n**外部链接**: [{opportunity.external_url}]({opportunity.external_url})\n"

            # 关键词字符串
            keywords_str = opportunity.keywords or ""

            content = f"""---
title: "{opportunity.title}"
author: "{opportunity.author}"
url: "{opportunity.url}"
source: 生财有术-风向标
category: "{opportunity.category or ''}"
date: {today.strftime('%Y-%m-%d')}
published_at: "{opportunity.published_at or ''}"
keywords: "{keywords_str}"
insight: ""{tags_yaml}
---

# {opportunity.title}

**作者**: {opportunity.author}
**发布时间**: {opportunity.published_at or '未知'}
**分类**: {opportunity.category or '未分类'}
**原文链接**: [查看原文]({opportunity.url})
{external_section}
## 智能提炼

> {summary}

## 关键词

{keywords_tags}

---

## 正文

{opportunity.content}

---

## 标签

{self._format_tags_inline(opportunity.tags)}

---

- [ ] 加入精选

## 启发笔记

[在此添加您的思考和笔记...]
"""
            file_path.write_text(content, encoding='utf-8')
            logger.debug(f"写入风向标: {file_path}")

            return str(file_path.relative_to(config.base_path))

        except Exception as e:
            logger.error(f"写入风向标失败 {opportunity.title}: {e}")
            return None

    def write_daily_summary(
        self,
        articles: list[Article],
        opportunities: list[Opportunity],
        date: datetime = None
    ) -> Optional[str]:
        """写入每日汇总"""
        date = date or datetime.now()
        date_str = date.strftime('%Y-%m-%d')
        file_path = self.paths['daily_summary'] / f"{date_str}.md"

        try:
            # 生成精华帖列表
            essence_lines = []
            for article in articles:
                safe_title = self._sanitize_filename(article.title)
                summary = (article.ai_summary or article.summary or "")[:150]
                tags = self._format_tags_inline(article.tags)
                essence_lines.append(f"""### [[精华帖/{date.strftime('%Y-%m')}/{safe_title}|{article.title}]]
- **作者**: {article.author}
- **标签**: {tags}
- **摘要**: {summary}
""")

            # 生成风向标列表
            opportunity_lines = []
            for opp in opportunities:
                safe_title = self._sanitize_filename(opp.title)
                summary = (opp.ai_summary or opp.summary or "")[:150]
                tags = self._format_tags_inline(opp.tags)
                opportunity_lines.append(f"""### [[风向标/{date.strftime('%Y-%m')}/{safe_title}|{opp.title}]]
- **作者**: {opp.author}
- **分类**: {opp.category or '未分类'}
- **标签**: {tags}
- **摘要**: {summary}
""")

            content = f"""---
date: {date_str}
essence_count: {len(articles)}
opportunity_count: {len(opportunities)}
---

# 📅 每日汇总 - {date_str}

> 今日新增 **{len(articles)}** 篇精华帖，**{len(opportunities)}** 条中标风向标

---

## 📚 精华帖

{chr(10).join(essence_lines) if essence_lines else '暂无新增精华帖'}

---

## 🎯 风向标（中标）

{chr(10).join(opportunity_lines) if opportunity_lines else '暂无新增风向标'}

---

## 📊 统计

| 类型 | 数量 |
|------|------|
| 精华帖 | {len(articles)} |
| 风向标 | {len(opportunities)} |
| **总计** | **{len(articles) + len(opportunities)}** |
"""
            file_path.write_text(content, encoding='utf-8')
            logger.info(f"写入每日汇总: {file_path}")

            return str(file_path.relative_to(config.base_path))

        except Exception as e:
            logger.error(f"写入每日汇总失败: {e}")
            return None

    def write_favorites(self) -> Optional[str]:
        """生成精选收藏页面（Dataview 查询）"""
        file_path = self.paths['favorites'] / "精选收藏.md"

        try:
            content = """---
cssclass: wide-page
---

# ⭐ 精选收藏

> 您标记为精选的内容会自动出现在这里

---

## 精选精华帖

```dataview
TABLE WITHOUT ID
  link(file.link, title) as "标题",
  author as "作者",
  date as "日期",
  tags as "标签"
FROM "精华帖"
WHERE contains(file.tasks.text, "加入精选") AND file.tasks.completed
SORT date DESC
```

---

## 精选风向标

```dataview
TABLE WITHOUT ID
  link(file.link, title) as "标题",
  author as "作者",
  category as "分类",
  date as "日期"
FROM "风向标"
WHERE contains(file.tasks.text, "加入精选") AND file.tasks.completed
SORT date DESC
```

---

## 有笔记的内容

```dataview
TABLE WITHOUT ID
  link(file.link, title) as "标题",
  author as "作者",
  date as "日期"
FROM "精华帖" OR "风向标"
WHERE length(file.content) > 0 AND contains(file.content, "## 启发笔记") AND !contains(file.content, "[在此添加")
SORT date DESC
```
"""
            file_path.write_text(content, encoding='utf-8')
            logger.info(f"生成精选收藏页面: {file_path}")

            return str(file_path.relative_to(config.base_path))

        except Exception as e:
            logger.error(f"生成精选收藏失败: {e}")
            return None


# 全局 Obsidian 写入器实例
obsidian_writer = ObsidianWriter()
