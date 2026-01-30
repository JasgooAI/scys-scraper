#!/usr/bin/env python3
"""生财有术信息抓取系统主程序"""
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from utils.config import config
from utils.logger import logger
from utils.notifier import notify_completion, notify_error, notify_login_required
from fetchers.base import Article, Opportunity
from processors.ai_processor import ai_processor
from storage.database import db
from storage.obsidian_writer import obsidian_writer


def run_collection():
    """运行收集任务"""
    start_time = time.time()

    print()
    print("=" * 60)
    print(f"🚀 生财有术信息抓取系统启动 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 检查配置
    if not Path(config.browser_profile).exists():
        print("❌ 未找到浏览器 Profile，请先运行 --login 登录")
        notify_login_required()
        return

    all_articles = []
    all_opportunities = []

    # 阶段1: 抓取精华帖
    print()
    print("【阶段 1/4】抓取精华帖")
    print("-" * 40)

    try:
        from fetchers.scys_fetcher import ScysFetcher
        fetcher = ScysFetcher()

        # 抓取精华帖
        articles = fetcher.fetch_essence_list()
        new_articles = [a for a in articles if db.is_new_article(a.url)]
        print(f"✓ 精华帖: {len(new_articles)} 篇新内容 / 共 {len(articles)} 篇")

        # 抓取详情
        for i, article in enumerate(new_articles):
            print(f"\r  抓取详情: {i+1}/{len(new_articles)}", end="", flush=True)
            detailed = fetcher.fetch_article_detail(article.url)
            if detailed:
                new_articles[i] = detailed
            time.sleep(config.get('fetch.delay_between_requests', 2))
        print()

        all_articles = new_articles
        db.log_fetch('essence', 'success', len(new_articles))

    except Exception as e:
        logger.error(f"抓取精华帖失败: {e}")
        db.log_fetch('essence', 'error', error=str(e))
        print(f"❌ 精华帖抓取失败: {e}")

    # 阶段2: 抓取风向标
    print()
    print("【阶段 2/4】抓取风向标")
    print("-" * 40)

    try:
        from fetchers.scys_fetcher import ScysFetcher
        fetcher = ScysFetcher()

        opportunities = fetcher.fetch_bid_list()
        new_opportunities = [o for o in opportunities if db.is_new_opportunity(o.url)]
        print(f"✓ 风向标: {len(new_opportunities)} 条新内容 / 共 {len(opportunities)} 条")

        all_opportunities = new_opportunities
        db.log_fetch('opportunity', 'success', len(new_opportunities))

    except Exception as e:
        logger.error(f"抓取风向标失败: {e}")
        db.log_fetch('opportunity', 'error', error=str(e))
        print(f"❌ 风向标抓取失败: {e}")

    # 检查是否有新内容
    if not all_articles and not all_opportunities:
        elapsed = time.time() - start_time
        print()
        print(f"📭 没有新内容，耗时 {elapsed:.1f}s")
        notify_completion(0, 0)
        return

    # 阶段3: AI 处理
    print()
    print("【阶段 3/4】AI 处理")
    print("-" * 40)

    if config.get('ai.enabled', True):
        if all_articles:
            all_articles = ai_processor.process_batch(all_articles, "精华帖")
        if all_opportunities:
            all_opportunities = ai_processor.process_batch(all_opportunities, "风向标")
    else:
        print("⏭️ AI 处理已禁用")

    # 阶段4: 保存和通知
    print()
    print("【阶段 4/4】保存 & 通知")
    print("-" * 40)

    # 保存精华帖
    saved_articles = 0
    for article in all_articles:
        file_path = obsidian_writer.write_article(article)
        if file_path:
            article_data = article.to_dict()
            article_data['file_path'] = file_path
            if db.add_article(article_data):
                saved_articles += 1

    # 保存风向标
    saved_opportunities = 0
    for opp in all_opportunities:
        file_path = obsidian_writer.write_opportunity(opp)
        if file_path:
            opp_data = opp.to_dict()
            opp_data['file_path'] = file_path
            if db.add_opportunity(opp_data):
                saved_opportunities += 1

    print(f"💾 已保存: {saved_articles} 篇精华帖, {saved_opportunities} 条风向标")

    # 生成每日汇总
    if saved_articles > 0 or saved_opportunities > 0:
        obsidian_writer.write_daily_summary(all_articles, all_opportunities)
        print("📊 每日汇总已生成")

    # 发送通知
    essence_titles = [a.title for a in all_articles]
    opportunity_titles = [o.title for o in all_opportunities]
    notify_completion(saved_articles, saved_opportunities, essence_titles, opportunity_titles)

    # 完成
    elapsed = time.time() - start_time
    stats = db.get_stats()

    print()
    print("=" * 60)
    print(f"✅ 收集完成！")
    print(f"   本次: 精华帖 {saved_articles} 篇, 风向标 {saved_opportunities} 条")
    print(f"   累计: 精华帖 {stats['total_articles']} 篇, 风向标 {stats['total_opportunities']} 条")
    print(f"   耗时: {elapsed:.1f}s")
    print("=" * 60)


def run_login():
    """运行登录流程"""
    print()
    print("=" * 60)
    print("🔐 生财有术登录")
    print("=" * 60)
    print()
    print("即将打开浏览器，请扫码登录...")
    print(f"Profile 将保存到: {config.browser_profile}")
    print()

    try:
        import subprocess
        result = subprocess.run([
            'agent-browser',
            '--profile', config.browser_profile,
            '--headed',
            'open', 'https://scys.com'
        ], capture_output=False)

        if result.returncode == 0:
            print()
            print("✅ 登录成功！Profile 已保存")
            print("   现在可以运行 python main.py 开始抓取")
        else:
            print()
            print("❌ 登录失败，请重试")

    except FileNotFoundError:
        print("❌ 未找到 agent-browser，请先安装")
        print("   npm install -g @anthropic/agent-browser")


def show_stats():
    """显示统计信息"""
    stats = db.get_stats()
    print()
    print("📊 生财有术抓取统计")
    print("=" * 40)
    print(f"精华帖总数: {stats['total_articles']}")
    print(f"风向标总数: {stats['total_opportunities']}")
    print(f"今日精华帖: {stats['today_articles']}")
    print(f"今日风向标: {stats['today_opportunities']}")
    print("=" * 40)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='生财有术信息抓取系统')
    parser.add_argument('--login', '-l', action='store_true', help='登录（扫码）')
    parser.add_argument('--stats', '-s', action='store_true', help='显示统计信息')
    parser.add_argument('--debug', '-d', action='store_true', help='调试模式')

    args = parser.parse_args()

    # 调试模式
    if args.debug:
        import logging
        logger.setLevel(logging.DEBUG)
        for handler in logger.handlers:
            handler.setLevel(logging.DEBUG)

    try:
        if args.login:
            run_login()
        elif args.stats:
            show_stats()
        else:
            run_collection()
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(0)
    except Exception as e:
        logger.error(f"运行错误: {e}", exc_info=True)
        print(f"\n❌ 错误: {e}")
        notify_error(str(e)[:100])
        sys.exit(1)


if __name__ == '__main__':
    main()
