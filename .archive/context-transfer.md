## Context Transfer

### Summary
完成了生财有术信息抓取系统的 **Phase 1: 项目初始化**。创建了完整的项目结构和核心模块框架，包括配置系统、数据库、AI 处理、Obsidian 写入、通知系统等。

### Key Decisions
- **技术栈**: 复用"优质信息源"项目架构（Python + SQLite + Agent Browser）
- **多 API 切换**: 智谱AI → DeepSeek → 本地Gemini，自动限流切换
- **存储结构**: 精华帖/风向标分开存储，每日汇总合并展示
- **登录保持**: Agent Browser Profile 持久化到 `~/.scys-profile`
- **飞书通知**: Webhook 卡片消息，包含标题列表和 Obsidian 跳转按钮

### Important Context
- 微信扫码登录已完成，Profile 保存在 `~/.scys-profile`
- Agent Browser 命令格式: `agent-browser --profile ~/.scys-profile open <url>`
- 精华帖列表页使用无限滚动（需模拟滚动加载）
- 发布时间格式: "X小时前"、"X天前"、"YYYY-MM-DD HH:MM"
- 飞书文档采用懒加载，需要滚动到底部才能获取完整内容

### Relevant Files
- `.archive/src/main.py` - 主程序入口，运行收集任务
- `.archive/src/fetchers/scys_fetcher.py` - **待完善**: Agent Browser 抓取器框架
- `.archive/src/fetchers/base.py` - Article/Opportunity 数据模型 + 时间解析
- `.archive/src/processors/ai_processor.py` - AI 处理（多 API 切换）
- `.archive/src/storage/database.py` - SQLite 去重与记录
- `.archive/src/storage/obsidian_writer.py` - Markdown 生成
- `.archive/src/utils/notifier.py` - 系统通知 + 飞书 Webhook
- `.archive/.system/config/config.yaml` - 配置文件（API密钥、浏览器、通知）
- `task_plan.md` - 完整方案文档（8 个阶段）
- `findings.md` - 网站结构分析（页面结构、CSS 选择器提示）
- `progress.md` - 进度跟踪

### Current State
**已完成**:
- Phase 1 项目初始化 ✅
- 目录结构、虚拟环境、配置文件、核心模块框架

**待完成**:
- Phase 2: Agent Browser 抓取器详细实现（解析精华帖列表、详情、风向标）
- Phase 3: 飞书文档处理
- Phase 4-8: AI 集成、存储、通知、定时任务、测试

**下一步具体任务**:
完善 `scys_fetcher.py` 中的解析逻辑：
1. `_parse_article_from_snapshot()` - 解析精华帖列表
2. `fetch_article_detail()` - 抓取精华帖详情（含飞书链接检测）
3. `_parse_opportunity_from_snapshot()` - 解析风向标列表

---

### Prompt for New Chat

```
项目：生财有术信息抓取系统

背景：我正在继续实施一个已完成 Phase 1 的项目，自动抓取 scys.com 的精华帖和风向标，存储到 Obsidian 知识库。

已完成：
- Phase 1 项目初始化 ✅（目录结构、核心模块、配置、虚拟环境）
- 微信扫码登录已完成，Profile 保存在 ~/.scys-profile

请先阅读以下文件了解完整上下文：
1. /Users/a1/Desktop/生财精华帖+风向标/task_plan.md - 完整方案
2. /Users/a1/Desktop/生财精华帖+风向标/findings.md - 网站结构分析
3. /Users/a1/Desktop/生财精华帖+风向标/progress.md - 进度跟踪

核心代码位置：
- /Users/a1/Desktop/生财精华帖+风向标/.archive/src/

关键配置：
- 飞书 Webhook: https://open.feishu.cn/open-apis/bot/v2/hook/e831afad-4314-49cd-80f4-2ecc1ada3748
- Agent Browser Profile: ~/.scys-profile

现在请继续 Phase 2（Agent Browser 抓取器开发），完善 scys_fetcher.py 中的解析逻辑：
1. 实现精华帖列表抓取（支持翻页）
2. 实现精华帖详情抓取（含飞书链接检测）
3. 实现风向标列表抓取
4. 实现 24 小时时间过滤
5. 实现标签提取
```
