# 生财有术信息抓取系统 - 项目方案

## 项目概述

**项目名称**：生财有术精华帖+风向标自动抓取系统
**目标**：每天自动抓取 scys.com 的精华帖和中标风向标，存储为 Obsidian 知识库
**技术栈**：Python + SQLite + Agent Browser（复用优质信息源架构）
**创建日期**：2026-01-30

---

## 核心需求

### 1. 抓取范围
| 内容类型 | 来源 URL | 抓取规则 |
|---------|---------|---------|
| 精华帖 | `https://scys.com/?tab=essence` | 过去 24 小时内发布的帖子 |
| 风向标（中标） | `https://scys.com/opportunity?tab=bid` | 过去 24 小时内中标的机会 |

### 2. 抓取时间
- **执行时间**：每天早上 8:00
- **定时方式**：macOS launchd

### 3. 内容处理
- **AI 处理**：提取关键词 + 生成摘要
- **标签提取**：从文章末尾自动识别
- **飞书文档**：
  - 优先：完整摘录（处理懒加载）
  - 降级：保留链接 + AI 摘要

### 4. 存储结构
```
生财精华帖+风向标/
├── 每日汇总/              ← 您每天主要查看的
│   └── 2026-01-30.md
├── 精选收藏.md            ← Dataview 动态聚合
├── 精华帖/
│   └── 2026-01/
│       └── [文章标题].md
├── 风向标/
│   └── 2026-01/
│       └── [机会标题].md
├── 飞书文档/
│   └── [文档标题].md
└── .archive/
    ├── src/               ← Python 源代码
    ├── .system/
    │   ├── config/
    │   │   ├── config.yaml
    │   │   └── sources.yaml
    │   ├── data/
    │   │   └── scys.db
    │   └── logs/
    └── .venv/
```

### 5. 通知方式
- **系统通知**：macOS 原生通知
- **飞书通知**：Webhook 卡片消息
  - Webhook: `https://open.feishu.cn/open-apis/bot/v2/hook/e831afad-4314-49cd-80f4-2ecc1ada3748`

---

## 技术架构

### 系统架构图
```
┌─────────────────────────────────────────────────────────────┐
│                    macOS launchd (每天 8:00)                 │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       main.py 主程序                         │
├─────────────────────────────────────────────────────────────┤
│  阶段1: 抓取    │  阶段2: AI处理   │  阶段3: 存储+通知       │
└─────────────────────────────────────────────────────────────┘
        │                  │                    │
        ▼                  ▼                    ▼
┌───────────────┐  ┌───────────────┐  ┌───────────────────────┐
│ Agent Browser │  │   AI API      │  │  Obsidian Writer      │
│ (带 profile)  │  │ (智谱/DeepSeek)│  │  + SQLite + 通知      │
└───────────────┘  └───────────────┘  └───────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────────┐
│                        scys.com                               │
│  ├── /?tab=essence (精华帖列表)                               │
│  ├── /articleDetail/xq_topic/xxx (精华帖详情)                 │
│  └── /opportunity?tab=bid (风向标中标)                        │
└───────────────────────────────────────────────────────────────┘
```

### 核心模块设计

#### 1. 抓取模块 (`fetchers/`)
```python
# scys_fetcher.py - Agent Browser 抓取器
class ScysFetcher:
    def __init__(self, profile_path="~/.scys-profile"):
        self.profile = profile_path

    def fetch_essence_list(self) -> List[Article]:
        """抓取精华帖列表（支持翻页）"""
        pass

    def fetch_article_detail(self, url: str) -> ArticleDetail:
        """抓取精华帖详情（含飞书链接检测）"""
        pass

    def fetch_bid_list(self) -> List[Opportunity]:
        """抓取风向标中标列表"""
        pass

    def fetch_feishu_doc(self, url: str) -> str:
        """抓取飞书文档内容（处理懒加载）"""
        pass
```

#### 2. AI 处理模块 (`processors/`)
```python
# ai_processor.py - 复用优质信息源的多 API 架构
class AIProcessor:
    def process(self, content: str) -> ProcessedContent:
        """提取关键词 + 生成摘要"""
        return {
            "summary": "...",      # 50-100 字摘要
            "keywords": [".."],    # 2-5 个关键词
        }
```

#### 3. 存储模块 (`storage/`)
```python
# obsidian_writer.py - Markdown 生成
# database.py - SQLite 去重和记录
```

#### 4. 通知模块 (`utils/`)
```python
# notifier.py - 系统通知 + 飞书 Webhook
```

---

## 实施阶段

### Phase 1: 项目初始化 `[待开始]`
- [ ] 创建项目目录结构
- [ ] 复制优质信息源的核心架构
- [ ] 配置 Python 虚拟环境
- [ ] 创建配置文件模板

### Phase 2: Agent Browser 抓取器开发 `[待开始]`
- [ ] 实现精华帖列表抓取（支持翻页）
- [ ] 实现精华帖详情抓取
- [ ] 实现风向标列表抓取
- [ ] 实现 24 小时时间过滤
- [ ] 实现标签提取

### Phase 3: 飞书文档处理 `[待开始]`
- [ ] 实现飞书文档检测
- [ ] 实现懒加载处理（滚动触发）
- [ ] 实现内容转 Markdown
- [ ] 实现降级方案（链接+摘要）

### Phase 4: AI 处理集成 `[待开始]`
- [ ] 复用优质信息源的 AI 处理模块
- [ ] 调整 Prompt（关键词+摘要）
- [ ] 测试多 API 切换

### Phase 5: Obsidian 存储 `[待开始]`
- [ ] 实现精华帖 Markdown 模板
- [ ] 实现风向标 Markdown 模板
- [ ] 实现每日汇总生成
- [ ] 实现精选收藏 Dataview 查询
- [ ] 实现 SQLite 去重

### Phase 6: 通知系统 `[待开始]`
- [ ] 实现系统通知
- [ ] 实现飞书 Webhook 卡片
- [ ] 设计卡片消息模板

### Phase 7: 定时任务配置 `[待开始]`
- [ ] 创建 launchd plist 文件
- [ ] 配置每天 8:00 执行
- [ ] 测试定时任务

### Phase 8: 测试与优化 `[待开始]`
- [ ] 端到端测试
- [ ] 错误处理完善
- [ ] 日志系统配置

---

## 配置文件设计

### config.yaml
```yaml
# API 配置（复用优质信息源）
api:
  base_url: "https://open.bigmodel.cn/api/paas/v4"
  api_key: "21520df934ee4acba73a77e8dd2c0e96.4IvcWJ6gKU2p71CN"
  model: "glm-4.7"

  backup_providers:
    - name: "DeepSeek"
      base_url: "https://api.deepseek.com/v1"
      api_key: "sk-3e5058782392434fa35c6c346570e0dd"
      model: "deepseek-chat"
    - name: "本地Gemini"
      base_url: "http://127.0.0.1:8045/v1"
      api_key: "sk-e30689ac534841d19fc12abddeecfc77"
      model: "gemini-3-flash"

# Agent Browser 配置
browser:
  profile_path: "~/.scys-profile"
  headed: false  # 定时任务时使用无头模式
  timeout: 30000

# 抓取配置
fetch:
  time_range_hours: 24  # 抓取过去 24 小时
  max_pages: 10         # 最大翻页数
  delay_between_requests: 2  # 请求间隔（秒）

# AI 处理配置
ai:
  enabled: true
  max_retries: 3
  cooldown_period: 300

# 通知配置
notification:
  system:
    enabled: true
    sound: true
  feishu:
    enabled: true
    webhook: "https://open.feishu.cn/open-apis/bot/v2/hook/e831afad-4314-49cd-80f4-2ecc1ada3748"

# 输出配置
output:
  base_path: "/Users/a1/Desktop/生财精华帖+风向标"
  essence_folder: "精华帖"
  opportunity_folder: "风向标"
  feishu_folder: "飞书文档"
  daily_folder: "每日汇总"
```

---

## Markdown 模板设计

### 精华帖模板
```markdown
---
title: "{{title}}"
author: "{{author}}"
url: "{{url}}"
source: 生财有术-精华帖
date: {{date}}
tags:
{{#tags}}
  - {{.}}
{{/tags}}
keywords:
{{#keywords}}
  - {{.}}
{{/keywords}}
---

# {{title}}

**作者**: {{author}}
**发布时间**: {{date}}
**原文链接**: [查看原文]({{url}})

## AI 摘要

> {{summary}}

## 关键词

{{#keywords}}
#{{.}}
{{/keywords}}

---

## 正文

{{content}}

{{#feishu_url}}
## 飞书文档

**文档链接**: [{{feishu_title}}]({{feishu_url}})

{{#feishu_content}}
### 文档内容

{{feishu_content}}
{{/feishu_content}}
{{/feishu_url}}

---

## 标签

{{#tags}}
[[{{.}}]]
{{/tags}}

---

- [ ] 加入精选

## 阅读笔记

[在此添加您的思考和笔记...]
```

### 每日汇总模板
```markdown
---
date: {{date}}
essence_count: {{essence_count}}
opportunity_count: {{opportunity_count}}
---

# 📅 每日汇总 - {{date}}

> 今日新增 **{{essence_count}}** 篇精华帖，**{{opportunity_count}}** 条中标风向标

---

## 📚 精华帖

{{#essence_articles}}
### [[{{file_path}}|{{title}}]]
- **作者**: {{author}}
- **标签**: {{tags_inline}}
- **摘要**: {{summary}}

{{/essence_articles}}

---

## 🎯 风向标（中标）

{{#opportunities}}
### [[{{file_path}}|{{title}}]]
- **作者**: {{author}}
- **标签**: {{tags_inline}}
- **摘要**: {{summary}}

{{/opportunities}}

---

## 📊 统计

| 类型 | 数量 |
|------|------|
| 精华帖 | {{essence_count}} |
| 风向标 | {{opportunity_count}} |
| 飞书文档 | {{feishu_count}} |
| **总计** | **{{total_count}}** |
```

### 精选收藏模板（Dataview）
```markdown
---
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
FROM "生财精华帖+风向标/精华帖"
WHERE contains(file.tasks.text, "加入精选") AND file.tasks.completed
SORT date DESC
```

---

## 精选风向标

```dataview
TABLE WITHOUT ID
  link(file.link, title) as "标题",
  author as "作者",
  date as "日期",
  tags as "标签"
FROM "生财精华帖+风向标/风向标"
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
FROM "生财精华帖+风向标"
WHERE length(file.content) > 0 AND contains(file.content, "## 阅读笔记") AND !contains(file.content, "[在此添加")
SORT date DESC
```
```

---

## 飞书通知卡片设计

```json
{
  "msg_type": "interactive",
  "card": {
    "config": {
      "wide_screen_mode": true
    },
    "header": {
      "title": {
        "tag": "plain_text",
        "content": "📢 生财有术每日更新 - {{date}}"
      },
      "template": "blue"
    },
    "elements": [
      {
        "tag": "div",
        "text": {
          "tag": "lark_md",
          "content": "**今日新增内容**\n\n📚 精华帖: **{{essence_count}}** 篇\n🎯 风向标: **{{opportunity_count}}** 条"
        }
      },
      {
        "tag": "hr"
      },
      {
        "tag": "div",
        "text": {
          "tag": "lark_md",
          "content": "**精华帖标题**\n{{#essence_titles}}\n• {{.}}\n{{/essence_titles}}"
        }
      },
      {
        "tag": "hr"
      },
      {
        "tag": "div",
        "text": {
          "tag": "lark_md",
          "content": "**风向标标题**\n{{#opportunity_titles}}\n• {{.}}\n{{/opportunity_titles}}"
        }
      },
      {
        "tag": "action",
        "actions": [
          {
            "tag": "button",
            "text": {
              "tag": "plain_text",
              "content": "查看每日汇总"
            },
            "type": "primary",
            "url": "obsidian://open?vault=生财精华帖%2B风向标&file=每日汇总%2F{{date}}"
          }
        ]
      }
    ]
  }
}
```

---

## 错误处理策略

| 错误类型 | 处理方式 |
|---------|---------|
| 登录失效 | 系统通知提醒重新扫码 |
| 网络超时 | 重试 3 次，间隔 5 秒 |
| AI API 限流 | 自动切换备用 API |
| 飞书文档无法访问 | 降级为链接+摘要 |
| 页面结构变化 | 记录错误日志，跳过该条目 |

---

## 依赖清单

```
# requirements.txt
pyyaml>=6.0.1           # 配置文件解析
openai>=1.0.0           # AI API 调用
python-dateutil>=2.8.2  # 日期处理
requests>=2.31.0        # HTTP 请求（通知）
```

**系统依赖**：
- Agent Browser (`agent-browser` CLI)
- Python 3.10+

---

## 下一步行动

1. **用户确认方案** - 确认以上设计是否符合预期
2. **开始实施 Phase 1** - 创建项目目录结构
3. **逐步实现各模块** - 按阶段推进

---

*方案版本: v1.0 | 最后更新: 2026-01-30*
