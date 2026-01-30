#!/usr/bin/env python3
"""调试解析逻辑"""
import subprocess
import re
import time


def get_snapshot():
    """获取页面快照"""
    # 先打开页面
    subprocess.run(['agent-browser', '--profile', '~/.scys-profile', 'open', 'https://scys.com/?tab=essence'],
                   capture_output=True, text=True)
    time.sleep(3)

    # 获取快照
    result = subprocess.run(['agent-browser', 'snapshot'], capture_output=True, text=True)
    return result.stdout


def parse_articles(snapshot: str):
    """解析文章"""
    articles = []
    lines = snapshot.split('\n')

    current_article = {}
    in_article = False
    content_lines = []
    seen_urls = set()

    print(f"总行数: {len(lines)}")

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # 检测文章卡片开始
        if 'img "用户头像"' in line:
            # 保存之前的
            if current_article and current_article.get('title'):
                current_article['content_preview'] = '\n'.join(content_lines).strip()
                articles.append(current_article)
                print(f"  -> 保存文章: {current_article.get('title', 'NO TITLE')[:30]}")

            current_article = {}
            content_lines = []
            in_article = True
            print(f"\n[行{i}] 发现用户头像，开始新文章")

            # 查找作者和时间
            for j in range(i+1, min(i+5, len(lines))):
                next_line = lines[j].strip()
                if next_line.startswith('- text:'):
                    author_time = next_line.replace('- text:', '').strip()
                    print(f"  作者时间行: {author_time[:50]}")
                    parts = author_time.split()
                    if len(parts) >= 2:
                        current_article['author'] = parts[0]
                        current_article['time'] = parts[-1]
                        print(f"  解析: 作者={parts[0]}, 时间={parts[-1]}")
                    break

            i += 1
            continue

        # 检测精华标题
        if in_article and '- text: 精华' in line:
            title_match = re.search(r'- text: 精华\s+(.+)', line)
            if title_match:
                current_article['title'] = title_match.group(1).strip()
                print(f"  标题: {current_article['title'][:50]}")

        # 检测AI速读
        if in_article and '- text: AI速读' in line:
            summary_match = re.search(r'- text: AI速读\s+(.+)', line)
            if summary_match:
                current_article['summary'] = summary_match.group(1)[:50]
                print(f"  摘要: {current_article['summary'][:30]}...")

        # 检测飞书链接
        if in_article and 'feishu.cn' in line:
            feishu_match = re.search(r'(https://[^\s"]+feishu\.cn/[^\s"]+)', line)
            if feishu_match:
                current_article['feishu_url'] = feishu_match.group(1)
                print(f"  飞书: {current_article['feishu_url'][:50]}...")

        # 检测 articleDetail 链接
        if in_article and '/articleDetail/' in line:
            url_match = re.search(r'/url:\s*(/articleDetail/[^\s]+)', line)
            if url_match:
                current_article['url'] = 'https://scys.com' + url_match.group(1)
                print(f"  URL: {current_article['url']}")

        # 检测标签
        if in_article and ('查看全文' in line or '展开全文' in line):
            if '查看全文' in line:
                tags_match = re.search(r'查看全文\s+(.+)', line)
            else:
                tags_match = re.search(r'展开全文\s+(.+)', line)
            if tags_match:
                current_article['tags'] = tags_match.group(1).split()[:5]
                print(f"  标签: {current_article.get('tags', [])}")

        # 检测卡片结束
        if in_article and '人点赞' in line:
            in_article = False
            print(f"  文章结束（点赞行）")

        i += 1

    # 保存最后一篇
    if current_article and current_article.get('title'):
        current_article['content_preview'] = '\n'.join(content_lines).strip()
        articles.append(current_article)
        print(f"  -> 保存最后文章: {current_article.get('title', 'NO TITLE')[:30]}")

    return articles


if __name__ == '__main__':
    print("获取快照...")
    snapshot = get_snapshot()
    print(f"快照长度: {len(snapshot)} 字符\n")

    # 保存快照用于分析
    with open('/tmp/scys_snapshot.txt', 'w') as f:
        f.write(snapshot)
    print("快照已保存到 /tmp/scys_snapshot.txt\n")

    print("开始解析...")
    articles = parse_articles(snapshot)

    print(f"\n{'='*60}")
    print(f"解析完成，共 {len(articles)} 篇文章")
    print('='*60)

    for i, a in enumerate(articles[:5], 1):
        print(f"\n[{i}] {a.get('title', 'NO TITLE')[:50]}")
        print(f"    作者: {a.get('author', 'N/A')}")
        print(f"    时间: {a.get('time', 'N/A')}")
        print(f"    标签: {a.get('tags', [])}")
        print(f"    URL: {a.get('url', 'N/A')}")
        if a.get('feishu_url'):
            print(f"    飞书: {a.get('feishu_url', '')[:50]}")
