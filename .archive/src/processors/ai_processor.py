"""AI 处理模块 - 支持多 API 提供商自动切换"""
import json
import re
import time
from dataclasses import dataclass
from typing import Optional, Callable, Union

from openai import OpenAI

from fetchers.base import Article, Opportunity
from utils.config import config
from utils.logger import logger


@dataclass
class APIProvider:
    """API 提供商配置"""
    name: str
    base_url: str
    api_key: str
    model: str
    is_available: bool = True
    cooldown_until: float = 0


class ProgressReporter:
    """进度报告器"""

    def __init__(self, total: int):
        self.total = total
        self.current = 0
        self.start_time = time.time()
        self.errors = []

    def update(self, title: str, provider: str = "", status: str = "processing"):
        """更新进度"""
        self.current += 1
        self._print_progress(title[:40], provider, status)

    def add_error(self, msg: str):
        """记录错误"""
        self.errors.append(msg)

    def _print_progress(self, title: str, provider: str, status: str):
        """打印进度条"""
        bar_len = 25
        filled = int(bar_len * self.current / self.total) if self.total > 0 else 0
        bar = "█" * filled + "░" * (bar_len - filled)

        elapsed = time.time() - self.start_time
        if self.current > 0:
            remaining = (self.total - self.current) * (elapsed / self.current)
            time_str = f"{int(remaining)}s" if remaining < 60 else f"{int(remaining // 60)}m{int(remaining % 60)}s"
        else:
            time_str = "..."

        status_icon = "⏳" if status == "processing" else ("✓" if status == "done" else "✗")
        line = f"\r{status_icon} [{bar}] {self.current}/{self.total} | 剩余:{time_str} | {provider} | {title}"
        print(f"{line:<100}", end="", flush=True)

    def finish(self):
        """完成处理"""
        elapsed = time.time() - self.start_time
        print()
        print(f"✅ AI 处理完成: {self.current}/{self.total} 条, 耗时 {elapsed:.1f}s, 错误 {len(self.errors)} 个")


class AIProcessor:
    """支持多 API 提供商的 AI 处理器"""

    def __init__(self):
        self.providers: list[APIProvider] = []
        self.clients: dict[str, OpenAI] = {}
        self.max_retries = 3
        self.retry_delay = 2
        self.cooldown_period = 300
        self.current_api_name = "unknown"

        self._init_providers()

    def _init_providers(self):
        """初始化 API 提供商列表"""
        # 主 API
        primary_key = config.api_key
        primary_url = config.api_base_url
        primary_model = config.api_model

        if primary_key and primary_url:
            self.providers.append(APIProvider(
                name="智谱AI",
                base_url=primary_url,
                api_key=primary_key,
                model=primary_model
            ))

        # 备用 API
        backup_apis = config.get("api.backup_providers", [])
        for api in backup_apis:
            if api.get("api_key") and api.get("base_url"):
                self.providers.append(APIProvider(
                    name=api.get("name", "备用API"),
                    base_url=api["base_url"],
                    api_key=api["api_key"],
                    model=api.get("model", "gpt-3.5-turbo")
                ))

        # 初始化客户端
        for provider in self.providers:
            try:
                self.clients[provider.name] = OpenAI(
                    base_url=provider.base_url,
                    api_key=provider.api_key
                )
                logger.info(f"已配置 API: {provider.name} ({provider.model})")
            except Exception as e:
                logger.warning(f"初始化 {provider.name} 失败: {e}")
                provider.is_available = False

        if not self.providers:
            logger.warning("未配置任何 API，AI 处理将被跳过")

    def _get_available_provider(self) -> tuple[Optional[APIProvider], Optional[OpenAI]]:
        """获取可用的 API 提供商"""
        current_time = time.time()

        for provider in self.providers:
            if provider.cooldown_until > current_time:
                continue
            if provider.is_available and provider.name in self.clients:
                return provider, self.clients[provider.name]

        # 所有提供商都不可用，等待冷却
        available = [p for p in self.providers if p.name in self.clients]
        if available:
            soonest = min(available, key=lambda p: p.cooldown_until)
            wait_time = max(0, soonest.cooldown_until - current_time)
            if wait_time > 0:
                logger.info(f"所有 API 限流中，等待 {int(wait_time)}s...")
                time.sleep(min(wait_time, 60))
            soonest.cooldown_until = 0
            return soonest, self.clients[soonest.name]

        return None, None

    def _mark_rate_limited(self, provider: APIProvider):
        """标记提供商被限流"""
        provider.cooldown_until = time.time() + self.cooldown_period
        logger.warning(f"{provider.name} 限流，冷却 {self.cooldown_period}s")

    def _build_prompt(self, content: str, content_type: str = "article") -> str:
        """构建 AI 处理提示"""
        content = content[:2000]  # 截断

        if content_type == "article":
            return f"""分析以下生财有术精华帖内容，输出纯JSON（禁止```代码块）:

内容: {content}

JSON格式:
{{"summary":"80-150字中文摘要，提炼核心观点和方法","keywords":"关键词1,关键词2,关键词3"}}"""
        else:
            return f"""分析以下生财有术风向标内容，输出纯JSON（禁止```代码块）:

内容: {content}

JSON格式:
{{"summary":"50-100字中文摘要，提炼商业机会要点","keywords":"关键词1,关键词2,关键词3"}}"""

    def _parse_response(self, response_text: str) -> Optional[dict]:
        """解析 AI 响应"""
        text = response_text.strip()

        # 移除 markdown code block
        if "```" in text:
            text = re.sub(r"^```(?:json)?\s*\n?", "", text)
            text = re.sub(r"\n?```\s*$", "", text)
            text = text.strip()

        # 尝试直接解析
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 提取 JSON 对象
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass

        # 正则提取
        try:
            result = {}
            for field in ["summary", "keywords"]:
                match = re.search(rf'"{field}"\s*:\s*"([^"]*)"', text)
                if match:
                    result[field] = match.group(1)
            if result.get("summary"):
                return result
        except:
            pass

        logger.warning(f"无法解析 AI 响应: {response_text[:100]}...")
        return None

    def process_item(
        self,
        item: Union[Article, Opportunity],
        progress: Optional[ProgressReporter] = None
    ) -> Union[Article, Opportunity]:
        """处理单条内容"""
        provider, client = self._get_available_provider()
        if not client:
            if progress:
                progress.add_error("无可用API")
            return item

        self.current_api_name = provider.name
        content_type = "article" if isinstance(item, Article) else "opportunity"
        prompt = self._build_prompt(item.content or item.title, content_type)

        for attempt in range(self.max_retries):
            try:
                response = client.chat.completions.create(
                    model=provider.model,
                    messages=[{"role": "user", "content": prompt}]
                )

                result = self._parse_response(response.choices[0].message.content)
                if result:
                    item.ai_summary = result.get("summary", "")
                    item.keywords = result.get("keywords", "")

                return item

            except Exception as e:
                error_msg = str(e)

                if "429" in error_msg or "rate" in error_msg.lower():
                    self._mark_rate_limited(provider)
                    provider, client = self._get_available_provider()
                    if not client:
                        if progress:
                            progress.add_error("所有API限流")
                        return item
                    continue

                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    if progress:
                        progress.add_error(f"{provider.name}: {error_msg[:50]}")
                    logger.warning(f"AI处理失败: {error_msg[:100]}")

        return item

    def process_batch(
        self,
        items: list[Union[Article, Opportunity]],
        content_type: str = "article"
    ) -> list[Union[Article, Opportunity]]:
        """批量处理"""
        if not self.providers or not items:
            return items

        total = len(items)
        progress = ProgressReporter(total)

        print(f"\n{'='*60}")
        print(f"🤖 AI 处理: {total} 条{content_type}")
        print(f"📡 可用 API: {', '.join(p.name for p in self.providers if p.is_available)}")
        print(f"{'='*60}\n")

        processed = []
        for i, item in enumerate(items):
            provider, _ = self._get_available_provider()
            provider_name = provider.name if provider else "无"

            progress.update(item.title, provider_name, "processing")

            processed_item = self.process_item(item, progress)
            processed.append(processed_item)

            if i + 1 < total:
                time.sleep(0.5)

        progress.finish()
        return processed


# 全局 AI 处理器实例
ai_processor = AIProcessor()
