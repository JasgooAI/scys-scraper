#!/usr/bin/env python3
"""测试抓取器解析逻辑"""
import sys
import os

# 添加 src 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from fetchers.scys_fetcher import ScysFetcher
from fetchers.base import parse_relative_time, is_within_hours


def test_essence_list():
    """测试精华帖列表抓取"""
    print("=" * 60)
    print("测试精华帖列表抓取...")
    print("=" * 60)

    fetcher = ScysFetcher()
    articles = fetcher.fetch_essence_list()

    print(f"\n找到 {len(articles)} 篇精华帖（24小时内）\n")

    for i, article in enumerate(articles[:5], 1):  # 只显示前5篇
        print(f"[{i}] {article.title}")
        print(f"    作者: {article.author}")
        print(f"    时间: {article.published_at}")
        print(f"    标签: {', '.join(article.tags) if article.tags else '无'}")
        print(f"    URL: {article.url}")
        if article.feishu_url:
            print(f"    飞书: {article.feishu_url}")
        print()

    return articles


def test_bid_list():
    """测试风向标列表抓取"""
    print("=" * 60)
    print("测试风向标列表抓取...")
    print("=" * 60)

    fetcher = ScysFetcher()
    opportunities = fetcher.fetch_bid_list()

    print(f"\n找到 {len(opportunities)} 条风向标（24小时内）\n")

    for i, opp in enumerate(opportunities[:5], 1):
        print(f"[{i}] {opp.title[:50]}...")
        print(f"    作者: {opp.author}")
        print(f"    时间: {opp.published_at}")
        print(f"    分类: {opp.category}")
        print(f"    标签: {', '.join(opp.tags) if opp.tags else '无'}")
        if opp.external_url:
            print(f"    外链: {opp.external_url}")
        print()

    return opportunities


def test_article_detail():
    """测试精华帖详情抓取"""
    print("=" * 60)
    print("测试精华帖详情抓取...")
    print("=" * 60)

    fetcher = ScysFetcher()

    # 先获取列表
    articles = fetcher.fetch_essence_list()

    if not articles:
        print("没有找到文章")
        return

    # 抓取第一篇的详情
    first_article = articles[0]
    print(f"\n抓取详情: {first_article.url}\n")

    detail = fetcher.fetch_article_detail(first_article.url)

    if detail:
        print(f"标题: {detail.title}")
        print(f"作者: {detail.author}")
        print(f"时间: {detail.published_at}")
        print(f"标签: {', '.join(detail.tags) if detail.tags else '无'}")
        print(f"飞书链接: {detail.feishu_url or '无'}")
        print(f"\n摘要:\n{detail.summary[:200] if detail.summary else '无'}...")
        print(f"\n正文预览:\n{detail.content[:500] if detail.content else '无'}...")
    else:
        print("详情抓取失败")

    return detail


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='测试抓取器')
    parser.add_argument('--essence', action='store_true', help='测试精华帖列表')
    parser.add_argument('--bid', action='store_true', help='测试风向标列表')
    parser.add_argument('--detail', action='store_true', help='测试精华帖详情')
    parser.add_argument('--all', action='store_true', help='测试全部')

    args = parser.parse_args()

    if args.all or (not args.essence and not args.bid and not args.detail):
        test_essence_list()
        print("\n")
        test_bid_list()
    else:
        if args.essence:
            test_essence_list()
        if args.bid:
            test_bid_list()
        if args.detail:
            test_article_detail()
