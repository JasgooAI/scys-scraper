"""配置加载模块 - 生财有术抓取系统"""
import os
import yaml
from pathlib import Path
from typing import Any


class Config:
    """配置管理器"""

    _instance = None
    _config: dict = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._config:
            self._load_config()

    @property
    def base_path(self) -> Path:
        """项目根目录（Obsidian vault）"""
        return Path(__file__).parent.parent.parent.parent

    @property
    def archive_path(self) -> Path:
        """归档目录（代码和配置）"""
        return self.base_path / '.archive'

    @property
    def config_path(self) -> Path:
        """配置文件目录"""
        return self.archive_path / '.system' / 'config'

    @property
    def data_path(self) -> Path:
        """数据目录"""
        return self.archive_path / '.system' / 'data'

    @property
    def logs_path(self) -> Path:
        """日志目录"""
        return self.archive_path / '.system' / 'logs'

    def _load_config(self) -> None:
        """加载配置文件"""
        config_file = self.config_path / 'config.yaml'
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}

    def reload(self) -> None:
        """重新加载配置"""
        self._config = {}
        self._load_config()

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置项，支持点分隔的键"""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default
        return value

    @property
    def api_key(self) -> str:
        """获取 API Key"""
        return self.get('api.api_key', '')

    @property
    def api_base_url(self) -> str:
        """获取 API Base URL"""
        return self.get('api.base_url', '')

    @property
    def api_model(self) -> str:
        """获取模型名称"""
        return self.get('api.model', 'glm-4.7')

    @property
    def browser_profile(self) -> str:
        """获取 Agent Browser profile 路径"""
        path = self.get('browser.profile_path', '~/.scys-profile')
        return os.path.expanduser(path)

    @property
    def browser_headed(self) -> bool:
        """是否使用有头模式"""
        return self.get('browser.headed', False)

    @property
    def browser_timeout(self) -> int:
        """浏览器超时时间（毫秒）"""
        return self.get('browser.timeout', 30000)

    @property
    def feishu_webhook(self) -> str:
        """飞书 Webhook URL"""
        return self.get('notification.feishu.webhook', '')

    @property
    def output_paths(self) -> dict:
        """获取输出路径配置"""
        return {
            'daily_summary': self.base_path / '01 每日汇总',
            'essence': self.base_path / '精华帖',
            'opportunity': self.base_path / '风向标',
            'feishu': self.base_path / '飞书文档',
            'favorites': self.base_path,
        }

    @property
    def db_path(self) -> Path:
        """数据库路径"""
        return self.data_path / 'scys.db'


# 全局配置实例
config = Config()
