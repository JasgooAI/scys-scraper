"""生财有术抓取器 - 使用 Agent Browser"""
import json
import re
import subprocess
import time
from datetime import datetime
from typing import Optional
from pathlib import Path

from .base import Article, Opportunity, parse_relative_time, is_within_hours
from utils.config import config
from utils.logger import logger


class ScysFetcher:
    """生财有术内容抓取器"""

    # 飞书文档域名模式
    FEISHU_PATTERNS = [
        r'feishu\.cn/wiki/',
        r'feishu\.cn/docx/',
        r'feishu\.cn/docs/',
    ]

    def __init__(self):
        self.profile = config.browser_profile
        self.headed = config.browser_headed
        self.timeout = config.browser_timeout
        self.time_range_hours = config.get('fetch.time_range_hours', 24)
        self.max_pages = config.get('fetch.max_pages', 10)
        self.delay = config.get('fetch.delay_between_requests', 2)
        self._seen_urls = set()  # 用于去重

    def _run_browser_command(self, *args) -> Optional[str]:
        """执行 Agent Browser 命令"""
        cmd = ['agent-browser', '--profile', self.profile]
        if self.headed:
            cmd.append('--headed')
        cmd.extend(args)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout // 1000 + 10
            )
            if result.returncode != 0:
                logger.error(f"Browser command failed: {result.stderr}")
                return None
            return result.stdout
        except subprocess.TimeoutExpired:
            logger.error("Browser command timeout")
            return None
        except Exception as e:
            logger.error(f"Browser command error: {e}")
            return None

    def _open_page(self, url: str) -> bool:
        """打开页面"""
        result = self._run_browser_command('open', url)
        if result is None:
            return False
        time.sleep(2)  # 等待页面加载
        return True

    def _get_snapshot(self) -> Optional[str]:
        """获取页面快照（Accessibility Tree）"""
        return self._run_browser_command('snapshot')

    def _eval_js(self, js_code: str) -> Optional[str]:
        """执行 JavaScript 代码"""
        return self._run_browser_command('eval', js_code)

    def _click(self, ref: str) -> bool:
        """点击元素"""
        result = self._run_browser_command('click', ref)
        return result is not None

    def _scroll(self, direction: str = 'down', amount: int = 500) -> bool:
        """滚动页面"""
        result = self._run_browser_command('scroll', direction, str(amount))
        return result is not None

    def _wait(self, ms: int = 1000) -> None:
        """等待"""
        time.sleep(ms / 1000)

    def _parse_article_from_snapshot(self, snapshot: str) -> list[dict]:
        """从快照解析精华帖列表

        精华帖卡片结构:
        - img "用户头像"
        - text: 作者名 时间（如 "比高 1天前"）
        - text: AI速读 ...
        - text: 精华 标题
        - paragraph: 正文预览...
        - text: 查看全文 标签1 标签2 ...
        - link "飞书链接" [ref=xxx]  (如果有)
        """
        articles = []
        lines = snapshot.split('\n')

        current_article = {}
        in_article = False
        content_lines = []

        i = 0
        while i < len(lines):
            line = lines[i].strip()

            # 检测文章卡片开始：用户头像 + 作者时间行
            if 'img "用户头像"' in line:
                # 保存之前的文章
                if current_article and current_article.get('title'):
                    current_article['content_preview'] = '\n'.join(content_lines).strip()
                    articles.append(current_article)

                # 开始新文章
                current_article = {}
                content_lines = []
                in_article = True

                # 查找作者和时间（下一行 text:）
                for j in range(i+1, min(i+5, len(lines))):
                    next_line = lines[j].strip()
                    if next_line.startswith('- text:'):
                        author_time = next_line.replace('- text:', '').strip()
                        # 解析 "作者名 时间" 或 "作者名 身份 时间"
                        parts = author_time.split()
                        if len(parts) >= 2:
                            # 时间通常是最后1-2个词（如 "1天前" 或 "航海家 1天前"）
                            time_str = self._extract_time_from_parts(parts)
                            author = parts[0]
                            current_article['author'] = author
                            current_article['time'] = time_str
                        break
                i += 1
                continue

            # 检测精华标记和标题
            if in_article and '- text: 精华' in line:
                # 提取标题（精华后面的内容）
                title_match = re.search(r'- text: 精华\s+(.+)', line)
                if title_match:
                    current_article['title'] = title_match.group(1).strip()

            # 检测AI速读摘要
            if in_article and '- text: AI速读' in line:
                summary_match = re.search(r'- text: AI速读\s+(.+)', line)
                if summary_match:
                    current_article['summary'] = summary_match.group(1).strip()

            # 收集正文段落
            if in_article and line.startswith('- paragraph'):
                para_match = re.search(r'- paragraph:\s*(.+)?', line)
                if para_match and para_match.group(1):
                    content_lines.append(para_match.group(1).strip())

            # 检测标签（查看全文后面）
            if in_article and '查看全文' in line:
                # 提取标签
                tags_match = re.search(r'查看全文\s+(.+)', line)
                if tags_match:
                    tags_str = tags_match.group(1).strip()
                    # 标签以空格分隔
                    current_article['tags'] = [t for t in tags_str.split() if t]

            # 检测展开全文后的标签
            if in_article and '展开全文' in line:
                tags_match = re.search(r'展开全文\s+(.+)', line)
                if tags_match:
                    tags_str = tags_match.group(1).strip()
                    current_article['tags'] = [t for t in tags_str.split() if t]

            # 检测文章链接
            if in_article and 'link' in line and '/articleDetail/' in line:
                url_match = re.search(r'/url:\s*(/articleDetail/[^\s]+)', line)
                if url_match:
                    current_article['url'] = 'https://scys.com' + url_match.group(1)

            # 检测飞书链接
            if in_article and 'feishu.cn' in line:
                feishu_match = re.search(r'https://[^\s"]+feishu\.cn/[^\s"]+', line)
                if feishu_match:
                    current_article['feishu_url'] = feishu_match.group(0)

            # 检测文章卡片结束（点赞数出现）
            if in_article and '等' in line and '人点赞' in line:
                in_article = False

            i += 1

        # 保存最后一篇文章
        if current_article and current_article.get('title'):
            current_article['content_preview'] = '\n'.join(content_lines).strip()
            articles.append(current_article)

        # 过滤掉没有 URL 的文章，并生成 URL
        result = []
        for article in articles:
            if not article.get('url') and article.get('title'):
                # 从标题生成搜索用的标识
                continue  # 暂时跳过没有URL的
            if article.get('url') and article['url'] not in self._seen_urls:
                self._seen_urls.add(article['url'])
                result.append(article)

        return result

    def _extract_time_from_parts(self, parts: list) -> str:
        """从分词中提取时间字符串"""
        # 常见时间格式: X小时前, X天前, X分钟前, 刚刚, 01-22
        time_patterns = [
            r'\d+小时前',
            r'\d+天前',
            r'\d+分钟前',
            r'刚刚',
            r'\d{1,2}-\d{1,2}',
            r'\d{4}-\d{2}-\d{2}',
        ]

        for part in reversed(parts):  # 从后往前找
            for pattern in time_patterns:
                if re.match(pattern, part):
                    return part

        # 如果最后两个词组合是时间
        if len(parts) >= 2:
            combined = parts[-2] + parts[-1]
            if re.match(r'\d+[小时天分钟]+前', combined):
                return combined

        return parts[-1] if parts else ''

    def _get_articles_via_js(self) -> list[dict]:
        """通过 JavaScript 从页面获取文章列表"""
        js_code = '''
        JSON.stringify(Array.from(document.querySelectorAll('.post-item')).map(item => {
            const html = item.outerHTML;
            const idMatch = html.match(/(\\d{15,})/);
            const titleEl = item.querySelector('.post-title');
            const nameEl = item.querySelector('.name');
            const timeEl = item.querySelector('[class*="time"], [class*="date"]');
            const summaryEl = item.querySelector('.ai-summary, [class*="summary"]');
            const tagsEl = item.querySelectorAll('.tag-name, [class*="tag-item"]');
            const feishuLink = item.querySelector('a[href*="feishu.cn"]');
            const isElite = item.querySelector('.elite-icon, [class*="elite"]') !== null;

            // 提取标签
            let tags = [];
            if (tagsEl.length > 0) {
                tags = Array.from(tagsEl).map(t => t.textContent?.trim()).filter(t => t);
            }

            return {
                id: idMatch ? idMatch[1] : null,
                title: titleEl?.textContent?.trim() || '',
                author: nameEl?.textContent?.trim() || '',
                time: timeEl?.textContent?.trim() || '',
                summary: summaryEl?.textContent?.replace('AI速读', '').trim() || '',
                tags: tags,
                feishu_url: feishuLink?.href || null,
                is_elite: isElite
            };
        }).filter(a => a.id && a.title))
        '''
        result = self._eval_js(js_code)
        if not result:
            return []

        try:
            # 解析 JSON 结果
            import json
            data = json.loads(result.strip().strip('"').replace('\\"', '"'))
            if isinstance(data, str):
                data = json.loads(data)
            return data
        except Exception as e:
            logger.error(f"解析文章列表失败: {e}")
            return []

    def _get_opportunities_via_js(self) -> list[dict]:
        """通过 JavaScript 从页面获取风向标列表"""
        js_code = '''
        JSON.stringify(Array.from(document.querySelectorAll('.post-item')).filter(item => {
            return item.textContent?.includes('中标');
        }).map(item => {
            const html = item.outerHTML;
            const idMatch = html.match(/(\\d{15,})/);
            const nameEl = item.querySelector('.name');
            const timeEl = item.querySelector('.date, [class*="time"]');
            const contentEl = item.querySelector('.post-content');
            const tagsEl = item.querySelectorAll('.tag-name, [class*="tag-item"]');
            const externalLink = item.querySelector('a[href]:not([href*="scys.com"]):not([href*="feishu.cn"])');

            let content = contentEl?.textContent?.trim() || '';
            // 清理内容中的换行符和多余空格
            content = content.replace(/[\\n\\r\\t]+/g, ' ').replace(/\\s+/g, ' ').slice(0, 300);

            // 提取分类
            let category = '';
            const categories = ['信息差', '市场洞察', '新玩法', '案例拆解'];
            for (const cat of categories) {
                if (content.includes(cat)) {
                    category = cat;
                    break;
                }
            }

            // 提取标签
            let tags = [];
            if (tagsEl.length > 0) {
                tags = Array.from(tagsEl).map(t => t.textContent?.trim()).filter(t => t);
            }

            return {
                id: idMatch ? idMatch[1] : null,
                author: nameEl?.textContent?.trim() || '',
                time: timeEl?.textContent?.trim() || '',
                content: content,
                category: category,
                tags: tags,
                external_url: externalLink?.href || null
            };
        }).filter(a => a.content))
        '''
        result = self._eval_js(js_code)
        if not result:
            return []

        try:
            import json
            # 清理结果字符串
            result = result.strip()
            if result.startswith('"') and result.endswith('"'):
                result = result[1:-1]
            result = result.replace('\\"', '"').replace('\\n', ' ').replace('\\r', ' ')
            data = json.loads(result)
            if isinstance(data, str):
                data = json.loads(data)
            return data
        except Exception as e:
            logger.error(f"解析风向标列表失败: {e}")
            return []
        """从快照解析风向标列表

        风向标卡片结构:
        - img "用户头像"
        - text: 作者名 时间
        - img (中标标记)
        - text: 中标
        - img (分类图标)
        - text: 分类（如 信息差、市场洞察）
        - text: 内容正文...
        - link "外部链接" (如果有)
        - text: 智能提炼 (如果有)
        - paragraph: 细分需求...
        - paragraph: 变现方式...
        - text: 标签1 标签2...
        """
        opportunities = []
        lines = snapshot.split('\n')

        current_opp = {}
        in_opp = False
        content_lines = []

        i = 0
        while i < len(lines):
            line = lines[i].strip()

            # 检测卡片开始
            if 'img "用户头像"' in line:
                # 保存之前的机会
                if current_opp and current_opp.get('content'):
                    opportunities.append(current_opp)

                current_opp = {}
                content_lines = []
                in_opp = True

                # 查找作者和时间
                for j in range(i+1, min(i+5, len(lines))):
                    next_line = lines[j].strip()
                    if next_line.startswith('- text:') and '中标' not in next_line:
                        author_time = next_line.replace('- text:', '').strip()
                        parts = author_time.split()
                        if len(parts) >= 2:
                            time_str = self._extract_time_from_parts(parts)
                            author = parts[0]
                            current_opp['author'] = author
                            current_opp['time'] = time_str
                        break
                i += 1
                continue

            # 检测中标标记
            if in_opp and '- text: 中标' in line:
                current_opp['is_bid'] = True

            # 检测分类（中标后的文本）
            if in_opp and current_opp.get('is_bid'):
                category_match = re.match(r'- text:\s*(信息差|市场洞察|新玩法|案例拆解)', line)
                if category_match:
                    current_opp['category'] = category_match.group(1)
                    # 分类后面可能跟着内容
                    remaining = line.replace(f'- text: {current_opp["category"]}', '').strip()
                    if remaining:
                        content_lines.append(remaining)

            # 收集内容（在分类之后的text和paragraph）
            if in_opp and current_opp.get('category'):
                # 普通文本内容
                if line.startswith('- text:') and '智能提炼' not in line:
                    text_content = line.replace('- text:', '').strip()
                    # 过滤掉点赞数等信息
                    if not re.match(r'^\d+$', text_content) and '等' not in text_content and '人点赞' not in text_content:
                        if not any(skip in text_content for skip in ['星球', '查看全部评论']):
                            content_lines.append(text_content)

                # 段落内容
                if line.startswith('- paragraph'):
                    para_match = re.search(r'- paragraph:\s*(.+)?', line)
                    if para_match and para_match.group(1):
                        content_lines.append(para_match.group(1).strip())

            # 检测智能提炼
            if in_opp and '- text: 智能提炼' in line:
                current_opp['has_summary'] = True

            # 检测智能提炼的细分需求和变现方式
            if in_opp and current_opp.get('has_summary'):
                if '细分需求' in line:
                    match = re.search(r'细分需求[：:]\s*(.+)', line)
                    if match:
                        current_opp['refined_need'] = match.group(1).strip()
                if '变现方式' in line:
                    match = re.search(r'变现方式[：:]\s*(.+)', line)
                    if match:
                        current_opp['monetization'] = match.group(1).strip()

            # 检测外部链接
            if in_opp and 'link' in line and '/url:' in line:
                url_match = re.search(r'/url:\s*(https?://[^\s]+)', line)
                if url_match:
                    external_url = url_match.group(1)
                    # 排除内部链接
                    if 'scys.com' not in external_url:
                        current_opp['external_url'] = external_url

            # 检测标签（图片后的文本行，包含平台名称）
            if in_opp and line.startswith('- text:'):
                text = line.replace('- text:', '').strip()
                # 识别常见标签
                possible_tags = ['小红书', '抖音', '闲鱼', '公众号', 'AI', '电商', '自媒体',
                                '出海', 'B站', '视频号', 'Reddit', 'YouTube']
                found_tags = [tag for tag in possible_tags if tag in text]
                if found_tags and not current_opp.get('tags'):
                    current_opp['tags'] = found_tags

            # 检测卡片结束
            if in_opp and '人点赞' in line:
                # 合并内容
                if content_lines:
                    current_opp['content'] = ' '.join(content_lines).strip()
                in_opp = False

            i += 1

        # 保存最后一条
        if current_opp and content_lines:
            current_opp['content'] = ' '.join(content_lines).strip()
            opportunities.append(current_opp)

        # 为每条生成唯一标识和URL
        result = []
        for opp in opportunities:
            if opp.get('content'):
                # 使用内容hash作为去重标识
                content_hash = hash(opp['content'][:100])
                opp['url'] = f"https://scys.com/opportunity?id={content_hash}"
                result.append(opp)

        return result

    def fetch_essence_list(self) -> list[Article]:
        """抓取精华帖列表"""
        logger.info("开始抓取精华帖列表...")

        # 打开精华帖页面
        if not self._open_page('https://scys.com/?tab=essence'):
            logger.error("无法打开精华帖页面")
            return []

        articles = []
        page = 0
        found_old_article = False

        while page < self.max_pages and not found_old_article:
            # 尝试使用 JavaScript 获取文章列表
            js_articles = self._get_articles_via_js()

            if js_articles:
                for item in js_articles:
                    # 解析时间
                    time_str = item.get('time', '')
                    pub_time = parse_relative_time(time_str)

                    if pub_time and is_within_hours(pub_time, self.time_range_hours):
                        # 构造文章 URL
                        article_id = item.get('id')
                        if article_id:
                            url = f"https://scys.com/articleDetail/xq_topic/{article_id}"

                            if url not in self._seen_urls:
                                self._seen_urls.add(url)
                                articles.append(Article(
                                    url=url,
                                    title=item.get('title', ''),
                                    author=item.get('author', ''),
                                    summary=item.get('summary', ''),
                                    published_at=pub_time.strftime('%Y-%m-%d %H:%M'),
                                    tags=item.get('tags', []),
                                    feishu_url=item.get('feishu_url'),
                                ))
                    elif pub_time:
                        # 超出时间范围
                        found_old_article = True
                        logger.info(f"已到达时间边界 ({time_str})，停止抓取")
                        break

            if found_old_article:
                break

            # 如果 JS 方法失败，回退到快照解析
            if not js_articles:
                snapshot = self._get_snapshot()
                if snapshot:
                    page_articles = self._parse_article_from_snapshot(snapshot)
                    for item in page_articles:
                        pub_time = parse_relative_time(item.get('time', ''))
                        if pub_time and is_within_hours(pub_time, self.time_range_hours):
                            if item.get('url') and item['url'] not in self._seen_urls:
                                self._seen_urls.add(item['url'])
                                articles.append(Article(
                                    url=item.get('url', ''),
                                    title=item.get('title', ''),
                                    author=item.get('author', ''),
                                    summary=item.get('summary', ''),
                                    published_at=pub_time.strftime('%Y-%m-%d %H:%M'),
                                    tags=item.get('tags', []),
                                ))
                        elif pub_time:
                            found_old_article = True
                            break

            # 滚动加载更多
            self._scroll('down', 800)
            self._wait(2000)
            page += 1

        logger.info(f"精华帖列表抓取完成: {len(articles)} 篇")
        return articles

    def _get_article_detail_via_js(self) -> Optional[dict]:
        """通过 JavaScript 从详情页获取文章数据"""
        js_code = '''
        (function() {
            // 获取文章容器
            const article = document.querySelector('.post-detail, .article-detail, [class*="detail"]') || document.body;

            // 提取标题 - 尝试多种选择器
            let title = '';
            const titleEl = document.querySelector('.post-title, .article-title, h1[class*="title"]');
            if (titleEl) {
                title = titleEl.textContent?.trim() || '';
            }
            // 如果没找到，尝试从页面标题获取
            if (!title) {
                const pageTitle = document.title || '';
                title = pageTitle.replace(/-.*$/, '').replace(/\\|.*$/, '').trim();
            }

            // 提取作者
            let author = '';
            const authorEl = document.querySelector('.name, .author-name, [class*="author"] .name');
            if (authorEl) {
                author = authorEl.textContent?.trim() || '';
            }

            // 提取发布时间
            let publishedAt = '';
            const timeEl = document.querySelector('.date, .time, [class*="time"], [class*="date"]');
            if (timeEl) {
                const timeText = timeEl.textContent?.trim() || '';
                // 匹配 2026-01-29 00:30 格式
                const match = timeText.match(/(\\d{4}-\\d{2}-\\d{2}\\s+\\d{2}:\\d{2})/);
                if (match) {
                    publishedAt = match[1];
                }
            }

            // 提取 AI 摘要
            let summary = '';
            const summaryEl = document.querySelector('[class*="ai-summary"], [class*="summary"]');
            if (summaryEl) {
                summary = summaryEl.textContent?.replace(/AI速读/g, '').trim() || '';
            }

            // 提取正文内容
            let content = '';
            const contentEl = document.querySelector('.post-content, .article-content, [class*="content"]');
            if (contentEl) {
                // 克隆节点以避免修改原始 DOM
                const clone = contentEl.cloneNode(true);
                // 移除不需要的元素
                clone.querySelectorAll('script, style, [class*="comment"], [class*="footer"]').forEach(el => el.remove());
                content = clone.innerText?.trim() || '';
            }

            // 提取标签
            let tags = [];
            const tagEls = document.querySelectorAll('.tag-name, [class*="tag-item"], .tags .tag');
            if (tagEls.length > 0) {
                tags = Array.from(tagEls).map(t => t.textContent?.trim()).filter(t => t && t.length < 20);
            }

            // 提取飞书链接
            let feishuUrl = null;
            let feishuTitle = null;
            const feishuLink = document.querySelector('a[href*="feishu.cn"]');
            if (feishuLink) {
                feishuUrl = feishuLink.href;
                feishuTitle = feishuLink.textContent?.trim() || null;
            }

            return JSON.stringify({
                title: title,
                author: author,
                published_at: publishedAt,
                summary: summary,
                content: content.slice(0, 5000),  // 限制长度
                tags: tags,
                feishu_url: feishuUrl,
                feishu_title: feishuTitle
            });
        })()
        '''
        result = self._eval_js(js_code)
        if not result:
            return None

        try:
            # 清理结果
            result = result.strip()
            if result.startswith('"') and result.endswith('"'):
                result = result[1:-1]
            result = result.replace('\\"', '"').replace('\\n', '\n')
            data = json.loads(result)
            return data
        except Exception as e:
            logger.error(f"解析详情页失败: {e}")
            return None

    def fetch_article_detail(self, url: str) -> Optional[Article]:
        """抓取精华帖详情"""
        logger.debug(f"抓取精华帖详情: {url}")

        if not self._open_page(url):
            return None

        # 等待页面加载
        self._wait(3000)

        # 使用 JavaScript 获取数据
        data = self._get_article_detail_via_js()

        if not data or not data.get('title'):
            logger.warning(f"无法解析文章详情: {url}")
            return None

        # 清理标题（去除多余内容，只保留第一句或前50字符）
        title = data.get('title', '')
        if len(title) > 80:
            # 尝试在句号、感叹号等处截断
            for sep in ['。', '！', '!', '？', '?', '\n']:
                if sep in title[:80]:
                    title = title[:title.index(sep)+1]
                    break
            else:
                title = title[:80]

        return Article(
            url=url,
            title=title.strip(),
            author=data.get('author', ''),
            content=data.get('content', ''),
            summary=data.get('summary', ''),
            published_at=data.get('published_at', ''),
            tags=data.get('tags', []),
            feishu_url=data.get('feishu_url'),
            feishu_title=data.get('feishu_title'),
        )

    def fetch_bid_list(self) -> list[Opportunity]:
        """抓取风向标中标列表"""
        logger.info("开始抓取风向标列表...")

        # 打开风向标中标页面
        if not self._open_page('https://scys.com/opportunity?tab=bid'):
            logger.error("无法打开风向标页面")
            return []

        opportunities = []
        page = 0
        found_old_item = False

        while page < self.max_pages and not found_old_item:
            # 使用 JavaScript 获取风向标列表
            js_items = self._get_opportunities_via_js()

            if js_items:
                for item in js_items:
                    time_str = item.get('time', '')
                    pub_time = parse_relative_time(time_str)

                    if pub_time and is_within_hours(pub_time, self.time_range_hours):
                        content = item.get('content', '')
                        title = content[:50] + '...' if len(content) > 50 else content

                        # 使用内容 hash 作为唯一标识
                        content_hash = abs(hash(content[:100])) % (10 ** 15)
                        url = f"https://scys.com/opportunity?id={content_hash}"

                        if url not in self._seen_urls:
                            self._seen_urls.add(url)
                            opportunities.append(Opportunity(
                                url=url,
                                title=title,
                                author=item.get('author', ''),
                                content=content,
                                summary=item.get('summary', ''),
                                published_at=pub_time.strftime('%Y-%m-%d %H:%M'),
                                tags=item.get('tags', []),
                                category=item.get('category', ''),
                                external_url=item.get('external_url', ''),
                            ))
                    elif pub_time:
                        found_old_item = True
                        logger.info(f"已到达时间边界 ({time_str})，停止抓取")
                        break

            if found_old_item:
                break

            # 滚动加载更多
            self._scroll('down', 800)
            self._wait(2000)
            page += 1

        logger.info(f"风向标列表抓取完成: {len(opportunities)} 条")
        return opportunities

    def fetch_feishu_doc(self, url: str) -> Optional[str]:
        """抓取飞书文档内容（处理懒加载）"""
        logger.debug(f"抓取飞书文档: {url}")

        if not self._open_page(url):
            return None

        # 等待页面加载
        self._wait(3000)

        # 处理懒加载：持续滚动直到内容不再变化
        last_content_length = 0
        max_scroll_attempts = 20

        for _ in range(max_scroll_attempts):
            self._scroll('down', 1000)
            self._wait(1000)

            # 检查内容长度
            result = self._eval_js("document.body.innerText?.length || 0")
            try:
                current_length = int(result.strip() if result else '0')
            except:
                current_length = 0

            if current_length == last_content_length:
                break
            last_content_length = current_length

        # 使用 JavaScript 获取文档内容
        content = self._get_feishu_content_via_js()
        if content:
            return self._clean_feishu_content(content)

        return None

    def _get_feishu_content_via_js(self) -> Optional[str]:
        """通过 JavaScript 获取飞书文档内容"""
        # 尝试获取主要内容区域
        js_code = '''
        (function() {
            // 尝试找到文档主体内容
            const contentEl = document.querySelector('[class*="doc-content"], [class*="wiki-content"], .lark-editor-container, [data-testid="doc-content"]');
            if (contentEl) {
                return contentEl.innerText;
            }

            // 备用：获取整个页面文本
            const body = document.body.innerText || '';

            // 清理导航等无关内容
            const lines = body.split('\\n');
            let startIdx = 0;
            let endIdx = lines.length;

            // 找到正文开始位置（通常在标题之后）
            for (let i = 0; i < lines.length; i++) {
                if (lines[i].includes('修改') && lines[i].match(/\\d+月\\d+日/)) {
                    startIdx = i + 1;
                    break;
                }
            }

            // 找到正文结束位置（评论区之前）
            for (let i = lines.length - 1; i >= 0; i--) {
                if (lines[i].includes('评论') || lines[i].includes('帮助中心')) {
                    endIdx = i;
                    break;
                }
            }

            return lines.slice(startIdx, endIdx).join('\\n');
        })()
        '''
        result = self._eval_js(js_code)
        if result:
            # 清理结果
            content = result.strip()
            if content.startswith('"') and content.endswith('"'):
                content = content[1:-1]
            content = content.replace('\\n', '\n').replace('\\t', '\t')
            return content
        return None

    def _clean_feishu_content(self, content: str) -> str:
        """清理飞书文档内容，转为 Markdown 格式"""
        lines = content.split('\n')
        cleaned_lines = []

        skip_patterns = [
            r'^登录/注册$',
            r'^帮助中心$',
            r'^效率指南$',
            r'^评论\(\d+\)$',
            r'^\d+月\d+日修改$',
            r'^与我分享$',
            r'^的文档库$',
        ]

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 跳过无关内容
            skip = False
            for pattern in skip_patterns:
                if re.match(pattern, line):
                    skip = True
                    break
            if skip:
                continue

            # 保留有效行
            # 清理行尾的特殊字符（飞书文档中的零宽字符等）
            line = re.sub(r'[\u200b\u200c\u200d\ufeff​]+', '', line)
            if line:
                cleaned_lines.append(line)

        return '\n\n'.join(cleaned_lines)
