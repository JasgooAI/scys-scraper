# 研究发现 - 生财有术信息抓取系统

## 网站结构分析

### 1. 精华帖列表页 (`/?tab=essence`)

**页面结构**：
- 导航栏：首页、小组、风向标、生财广场、航海实战、线下聚会、AI问答
- Tab 切换：热门、精华、全部、关注、官方专栏
- 日期筛选器
- 排序：最新发布

**文章卡片结构**：
```
- 用户头像
- 用户名 + 发布时间（如 "23小时前"、"1天前"）
- AI 速读摘要
- 文章内容预览
- "查看全文" 或 "展开全文" 按钮
- 标签列表（如 "小红书 生财认知 投放推广 项目实操"）
- 互动数据：点赞、评论、收藏、分享
```

**发布时间格式**：
- `X小时前`
- `X天前`
- `YYYY-MM-DD HH:MM`（详情页）

**分页机制**：
- 滚动加载更多（无限滚动）
- 需要模拟滚动来加载更多内容

---

### 2. 精华帖详情页 (`/articleDetail/xq_topic/xxx`)

**页面结构**：
```
- 作者名 + 发布时间（完整格式：2026-01-29 00:30）
- AI 速读摘要
- "精华" 标记 + 文章标题
- 正文内容（paragraph 列表）
- 标签（文章末尾，空格分隔）
- 互动数据
- 评论区
```

**标签位置**：
- 在文章正文结束后
- 格式：`标签1 标签2 标签3 标签4`
- 示例：`小红书 生财认知 投放推广 项目实操`

**飞书链接特征**：
- 域名：`feishu.cn/wiki/xxx` 或 `shengcaiyoushu01.feishu.cn/wiki/xxx`
- 在正文中以链接形式出现
- 示例：`https://shengcaiyoushu01.feishu.cn/wiki/Tu6FwRLhNiXC5UkbROLcBy9BnRd`

---

### 3. 风向标中标页 (`/opportunity?tab=bid`)

**页面结构**：
- Tab 切换：热门、中标、全部、关注
- 分类筛选：全部、AI、出海、IP、小红书、视频号、抖音、电商

**卡片结构**：
```
- 用户头像
- 用户名 + 发布时间
- "中标" 标记
- 内容正文
- 外部链接（如有）
- "智能提炼" 摘要（部分内容有）
- 图片（如有）
- 标签
- 互动数据
```

---

## Agent Browser 使用发现

### Profile 持久化
- 命令：`agent-browser --profile ~/.scys-profile open <url>`
- Profile 保存位置：`~/.scys-profile/`
- 保存内容：cookies、localStorage、登录会话
- 有效期：通常几周到几个月

### Headed 模式
- 命令：`agent-browser --profile ~/.scys-profile --headed open <url>`
- 用于首次登录扫码

### Snapshot 命令
- 命令：`agent-browser snapshot`
- 返回：Accessibility tree with refs
- 格式：YAML 风格的树形结构
- 用于 AI 解析页面结构

### 元素操作
- 点击：`agent-browser click @ref`
- 滚动：`agent-browser scroll down 500`
- 等待：`agent-browser wait 2000`

---

## 优质信息源项目架构参考

### 目录结构
```
优质信息源/
├── .archive/
│   ├── src/
│   │   ├── main.py           # 主程序入口
│   │   ├── fetchers/         # 抓取器模块
│   │   ├── processors/       # AI 处理模块
│   │   ├── storage/          # 存储模块
│   │   └── utils/            # 工具模块
│   ├── .system/
│   │   ├── config/           # 配置文件
│   │   ├── data/             # SQLite 数据库
│   │   └── logs/             # 日志
│   └── .venv/                # 虚拟环境
├── 文章/                      # Markdown 文章
├── 每日汇总/                   # 每日报告
└── README.md
```

### API 密钥（可复用）
| API | Base URL | Model |
|-----|----------|-------|
| 智谱 AI | `https://open.bigmodel.cn/api/paas/v4` | glm-4.7 |
| DeepSeek | `https://api.deepseek.com/v1` | deepseek-chat |
| 本地 Gemini | `http://127.0.0.1:8045/v1` | gemini-3-flash |

### AI 处理流程
1. 构建 Prompt
2. 发送到 AI API
3. 解析 JSON 响应
4. 限流处理（自动切换 API）
5. 降级处理（跳过 AI 继续保存）

### Obsidian 文件格式
- Frontmatter 元数据
- `- [ ] 加入精选` checkbox
- `## 阅读笔记` 区域
- Dataview 查询支持

---

## 飞书文档处理发现

### 懒加载特性
- 飞书文档采用懒加载
- 需要滚动到底部才能加载完整内容
- 处理方案：循环滚动直到内容不再变化

### 内容提取
- 文档正文在 DOM 中可访问
- 可通过 Agent Browser 获取
- 需要转换为 Markdown 格式

### 降级方案
- 保留原文档链接
- AI 生成摘要
- 记录抓取失败原因

---

## 时间过滤逻辑

### 发布时间解析
```python
def parse_relative_time(text: str) -> datetime:
    """
    解析相对时间：
    - "23小时前" -> 23 hours ago
    - "1天前" -> 1 day ago
    - "2026-01-29 00:30" -> exact datetime
    """
    pass
```

### 24 小时过滤
```python
def is_within_24_hours(publish_time: datetime) -> bool:
    now = datetime.now()
    delta = now - publish_time
    return delta.total_seconds() < 24 * 60 * 60
```

---

## 潜在风险

| 风险 | 影响 | 缓解措施 |
|-----|------|---------|
| 网站结构变化 | 抓取失败 | 模块化设计，易于调整 |
| 登录状态失效 | 无法访问 | 定期检查，通知提醒 |
| 反爬虫机制 | 请求被拦截 | 合理延迟，模拟真实行为 |
| 飞书文档无权限 | 无法摘录 | 降级方案 |
| AI API 不稳定 | 处理失败 | 多 API 切换 |

---

*最后更新: 2026-01-30*
