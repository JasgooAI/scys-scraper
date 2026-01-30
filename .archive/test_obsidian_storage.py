#!/usr/bin/env python3
"""Obsidian 存储模块测试脚本"""
import sys
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from fetchers.base import Article, Opportunity
from storage.obsidian_writer import obsidian_writer
from storage.database import db


def test_obsidian_storage():
    """测试 Obsidian 存储功能"""
    print("\n" + "=" * 60)
    print("🧪 Obsidian 存储模块测试")
    print("=" * 60 + "\n")

    # 创建测试数据（模拟 AI 处理后的结果）
    test_articles = [
        Article(
            url="https://scys.com/articleDetail/xq_topic/test001",
            title="【测试】小红书变现完整攻略",
            author="测试作者A",
            content="""
这是测试正文内容。

## 核心方法

1. 找准垂直领域
2. 建立个人IP
3. 坚持日更

## 变现方式

- 接广告
- 带货
- 知识付费
            """.strip(),
            summary="原文摘要：小红书变现方法论",
            published_at="2026-01-30 10:00",
            tags=["小红书", "变现", "副业"],
            ai_summary="本文分享小红书变现核心方法，包括找准垂直领域、建立个人IP、坚持日更等，变现方式涵盖接广告、带货和知识付费。",
            keywords="小红书变现,个人IP,垂直领域,知识付费",
            feishu_url="https://example.feishu.cn/wiki/test123",
            feishu_title="详细操作手册"
        ),
        Article(
            url="https://scys.com/articleDetail/xq_topic/test002",
            title="【测试】AI工具效率提升指南",
            author="测试作者B",
            content="AI工具使用技巧测试内容...",
            published_at="2026-01-30 11:00",
            tags=["AI", "效率"],
            ai_summary="分享ChatGPT、Midjourney等AI工具的实战技巧。",
            keywords="AI工具,ChatGPT,效率提升"
        )
    ]

    test_opportunities = [
        Opportunity(
            url="https://scys.com/opportunity?id=test001",
            title="【测试】抖音本地生活0门槛机会...",
            author="测试发现者",
            content="抖音本地生活团购达人门槛降低，0粉丝可申请，佣金5-15%，适合有时间的朋友。",
            category="信息差",
            published_at="2026-01-30 09:00",
            tags=["抖音", "本地生活"],
            ai_summary="抖音本地生活团购达人招募，0粉丝门槛，通过发布探店视频获取佣金。",
            keywords="抖音,本地生活,团购达人",
            external_url="https://example.com/detail"
        )
    ]

    # 测试 1: 写入精华帖
    print("-" * 40)
    print("测试 1: 写入精华帖")
    print("-" * 40)

    for article in test_articles:
        file_path = obsidian_writer.write_article(article)
        if file_path:
            print(f"✅ 已写入: {file_path}")
        else:
            print(f"❌ 写入失败: {article.title}")

    # 测试 2: 写入风向标
    print("\n" + "-" * 40)
    print("测试 2: 写入风向标")
    print("-" * 40)

    for opp in test_opportunities:
        file_path = obsidian_writer.write_opportunity(opp)
        if file_path:
            print(f"✅ 已写入: {file_path}")
        else:
            print(f"❌ 写入失败: {opp.title}")

    # 测试 3: 生成每日汇总
    print("\n" + "-" * 40)
    print("测试 3: 生成每日汇总")
    print("-" * 40)

    summary_path = obsidian_writer.write_daily_summary(test_articles, test_opportunities)
    if summary_path:
        print(f"✅ 每日汇总: {summary_path}")
    else:
        print("❌ 每日汇总生成失败")

    # 测试 4: 更新精选收藏页面
    print("\n" + "-" * 40)
    print("测试 4: 精选收藏页面")
    print("-" * 40)

    favorites_path = obsidian_writer.write_favorites()
    if favorites_path:
        print(f"✅ 精选收藏: {favorites_path}")
    else:
        print("❌ 精选收藏生成失败")

    # 测试 5: 数据库记录
    print("\n" + "-" * 40)
    print("测试 5: 数据库操作")
    print("-" * 40)

    # 添加到数据库
    for article in test_articles:
        article_data = article.to_dict()
        article_data['file_path'] = f"精华帖/2026-01/{article.title}.md"

        if db.is_new_article(article.url):
            db_id = db.add_article(article_data)
            if db_id:
                print(f"✅ 数据库记录: ID={db_id}, {article.title[:30]}...")
        else:
            print(f"⏭️ 已存在: {article.title[:30]}...")

    for opp in test_opportunities:
        opp_data = opp.to_dict()
        opp_data['file_path'] = f"风向标/2026-01/{opp.title}.md"

        if db.is_new_opportunity(opp.url):
            db_id = db.add_opportunity(opp_data)
            if db_id:
                print(f"✅ 数据库记录: ID={db_id}, {opp.title[:30]}...")
        else:
            print(f"⏭️ 已存在: {opp.title[:30]}...")

    # 记录抓取日志
    db.log_fetch('test', 'success', len(test_articles) + len(test_opportunities))
    print("✅ 抓取日志已记录")

    # 显示统计
    print("\n" + "-" * 40)
    print("测试 6: 统计信息")
    print("-" * 40)

    stats = db.get_stats()
    print(f"📊 精华帖总数: {stats['total_articles']}")
    print(f"📊 风向标总数: {stats['total_opportunities']}")
    print(f"📊 今日精华帖: {stats['today_articles']}")
    print(f"📊 今日风向标: {stats['today_opportunities']}")

    # 验证文件内容
    print("\n" + "-" * 40)
    print("测试 7: 验证文件内容")
    print("-" * 40)

    from utils.config import config

    # 检查每日汇总
    today = datetime.now().strftime('%Y-%m-%d')
    daily_file = config.output_paths['daily_summary'] / f"{today}.md"
    if daily_file.exists():
        content = daily_file.read_text()
        has_frontmatter = content.startswith('---')
        has_articles = '精华帖' in content
        has_opps = '风向标' in content
        print(f"✅ 每日汇总验证: frontmatter={has_frontmatter}, 精华帖={has_articles}, 风向标={has_opps}")
    else:
        print(f"❌ 每日汇总文件不存在: {daily_file}")

    print("\n" + "=" * 60)
    print("✅ Obsidian 存储模块测试完成")
    print("=" * 60 + "\n")

    return True


if __name__ == '__main__':
    try:
        success = test_obsidian_storage()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
