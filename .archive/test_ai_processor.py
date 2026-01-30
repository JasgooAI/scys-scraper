#!/usr/bin/env python3
"""AI 处理模块测试脚本"""
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from fetchers.base import Article, Opportunity
from processors.ai_processor import AIProcessor


def test_ai_processor():
    """测试 AI 处理器"""
    print("\n" + "=" * 60)
    print("🧪 AI 处理模块测试")
    print("=" * 60 + "\n")

    # 创建测试数据
    test_articles = [
        Article(
            url="https://scys.com/test/1",
            title="如何通过小红书月入过万的完整方法论",
            author="测试作者",
            content="""
            这篇文章分享小红书变现的核心方法：
            1. 找准垂直领域，专注做好内容
            2. 建立个人IP，打造差异化定位
            3. 通过接广告、带货、知识付费等方式变现
            4. 坚持日更，用数据复盘优化
            关键是要有耐心，前3个月是最难的积累期。
            """,
            tags=["小红书", "变现", "副业"]
        ),
        Article(
            url="https://scys.com/test/2",
            title="AI工具提升工作效率10倍的实战技巧",
            author="效率达人",
            content="""
            分享几个我每天都在用的AI工具：
            1. ChatGPT - 写文案、改文章、头脑风暴
            2. Midjourney - 快速生成配图
            3. Notion AI - 整理笔记和会议纪要
            核心心得：AI是助手不是替代，要学会提问技巧。
            """,
            tags=["AI", "效率", "工具"]
        )
    ]

    test_opportunities = [
        Opportunity(
            url="https://scys.com/opp/1",
            title="抖音本地生活团购达人招募，0粉丝可做",
            author="探店王",
            content="""
            发现一个信息差机会：抖音本地生活团购达人门槛降低了，
            0粉丝就能申请，主要是发布探店视频，每单佣金5-15%，
            适合有时间的朋友，我已经做了2个月，月入5000+。
            """,
            category="信息差",
            tags=["抖音", "本地生活", "团购"]
        )
    ]

    # 初始化 AI 处理器
    print("📡 初始化 AI 处理器...")
    processor = AIProcessor()

    if not processor.providers:
        print("❌ 没有可用的 API 提供商，请检查配置")
        return False

    print(f"✓ 可用 API: {', '.join(p.name for p in processor.providers)}\n")

    # 测试单条处理
    print("-" * 40)
    print("测试 1: 单条精华帖处理")
    print("-" * 40)

    article = test_articles[0]
    print(f"📝 标题: {article.title}")
    print(f"📄 内容长度: {len(article.content)} 字符")

    processed = processor.process_item(article)

    if processed.ai_summary:
        print(f"✅ AI 摘要: {processed.ai_summary[:100]}...")
        print(f"✅ 关键词: {processed.keywords}")
    else:
        print("⚠️ AI 处理未返回结果（可能是 API 问题）")

    # 测试批量处理
    print("\n" + "-" * 40)
    print("测试 2: 批量精华帖处理")
    print("-" * 40)

    processed_articles = processor.process_batch(test_articles, "精华帖")

    success_count = sum(1 for a in processed_articles if a.ai_summary)
    print(f"\n📊 处理结果: {success_count}/{len(test_articles)} 条成功")

    # 测试风向标处理
    print("\n" + "-" * 40)
    print("测试 3: 风向标处理")
    print("-" * 40)

    processed_opps = processor.process_batch(test_opportunities, "风向标")

    success_count = sum(1 for o in processed_opps if o.ai_summary)
    print(f"\n📊 处理结果: {success_count}/{len(test_opportunities)} 条成功")

    # 输出详细结果
    print("\n" + "=" * 60)
    print("📋 详细处理结果")
    print("=" * 60)

    for i, article in enumerate(processed_articles, 1):
        print(f"\n【精华帖 {i}】{article.title}")
        print(f"  摘要: {article.ai_summary or '(无)'}")
        print(f"  关键词: {article.keywords or '(无)'}")

    for i, opp in enumerate(processed_opps, 1):
        print(f"\n【风向标 {i}】{opp.title}")
        print(f"  摘要: {opp.ai_summary or '(无)'}")
        print(f"  关键词: {opp.keywords or '(无)'}")

    print("\n" + "=" * 60)
    print("✅ AI 处理模块测试完成")
    print("=" * 60 + "\n")

    return True


if __name__ == '__main__':
    try:
        success = test_ai_processor()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
