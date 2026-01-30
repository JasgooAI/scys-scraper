# 生财有术自动抓取系统

自动抓取「生财有术」社区的精华帖和风向标，存储为 Obsidian 笔记，支持 AI 摘要、每日汇总和飞书通知。

## 功能特性

- 🔄 **自动抓取**：每日定时抓取精华帖和风向标
- 🤖 **AI 摘要**：自动生成内容摘要和关键词
- 📝 **Obsidian 集成**：生成 Markdown 笔记，支持 Dataview 查询
- 📊 **每日汇总**：自动生成每日内容汇总页
- 🔔 **多渠道通知**：支持 macOS 系统通知 + 飞书 Webhook
- ⏰ **定时任务**：基于 macOS launchd 的定时执行

## 项目结构

```
生财精华帖+风向标/
├── .archive/                    # 代码和配置
│   ├── src/                     # 源代码
│   │   ├── main.py              # 主入口
│   │   ├── fetchers/            # 抓取模块
│   │   ├── processors/          # AI 处理
│   │   ├── storage/             # 存储模块
│   │   └── utils/               # 工具类
│   ├── .system/
│   │   ├── config/              # 配置文件
│   │   ├── data/                # SQLite 数据库
│   │   └── logs/                # 运行日志
│   └── launchd_manager.sh       # 定时任务管理
├── 精华帖/                       # 精华帖笔记
├── 风向标/                       # 风向标笔记
├── 01 每日汇总/                  # 每日汇总
├── 飞书文档/                     # 飞书文档备份
└── 00 精选收藏.md                # 个人精选
```

## 安装

### 1. 克隆仓库

```bash
git clone https://github.com/your-username/scys-scraper.git
cd scys-scraper
```

### 2. 创建虚拟环境

```bash
cd .archive
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. 安装 Agent Browser

```bash
# 需要 Node.js 环境
npx --yes anthropic-agent-browser
```

### 4. 配置

```bash
# 复制配置模板
cp .system/config/config.yaml.example .system/config/config.yaml

# 编辑配置文件，填入你的：
# - API Key（智谱AI / DeepSeek）
# - 飞书 Webhook URL
# - Obsidian vault 路径
```

### 5. 首次登录

```bash
# 有头模式运行，扫码登录生财有术
python src/main.py --headed
```

登录成功后，浏览器会话会保存在 `~/.scys-profile`，后续可无头运行。

## 使用

### 手动运行

```bash
cd .archive
source .venv/bin/activate
python src/main.py
```

### 设置定时任务

```bash
# 安装定时任务（每天 8:00 运行）
./launchd_manager.sh install

# 查看状态
./launchd_manager.sh status

# 卸载
./launchd_manager.sh uninstall
```

## Obsidian 集成

### 必需插件

- [Dataview](https://github.com/blacksmithgu/obsidian-dataview) - 用于动态查询和精选收藏

### 精选收藏

在任意笔记中勾选 `- [x] 加入精选` 复选框，即可在「00 精选收藏.md」中看到该笔记。

## 配置说明

| 配置项 | 说明 |
|--------|------|
| `api.api_key` | AI API 密钥（智谱AI / DeepSeek） |
| `browser.headed` | 是否显示浏览器窗口（调试用） |
| `fetch.time_range_hours` | 抓取时间范围（小时） |
| `notification.feishu.webhook` | 飞书机器人 Webhook |

## 依赖

- Python 3.9+
- Node.js 18+（用于 Agent Browser）
- macOS（定时任务使用 launchd）

## License

MIT
