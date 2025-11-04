# 竞品监控 Agent

基于 LangGraph 和 LangChain 构建的智能竞品监控系统，自动抓取竞品网站、分析关键词、检测变化，并通过 AI 生成洞察报告。

## 功能特性

- 自动网页抓取：定期抓取竞品网站内容
- 关键词分析：智能分析内容中的关键词出现情况
- 变化检测：对比历史数据，自动检测内容变化
- AI 洞察生成：使用 LLM 生成深度洞察报告
- 多渠道通知：支持邮件、Slack 等通知渠道
- 数据持久化：自动保存监控历史数据

## 项目结构

```
Competitor_Monitoring/
├── config.json              # 配置文件
├── main.py                  # 主入口文件
├── requirements.txt         # Python 依赖
├── README.md               # 项目说明
├── src/                    # 源代码目录
│   ├── __init__.py
│   ├── agents/             # Agent 模块
│   │   ├── __init__.py
│   │   └── graph.py        # LangGraph 工作流定义
│   ├── tools/              # 工具模块
│   │   ├── __init__.py
│   │   └── tools.py        # 监控工具实现
│   └── utils/              # 工具函数
│       └── __init__.py
├── data/                   # 数据存储目录
│   └── monitoring_results.json
└── logs/                   # 日志目录
    └── competitor_monitor.log
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件并设置必要的环境变量：

```bash
# OpenAI API Key（必需）
OPENAI_API_KEY=your_openai_api_key_here

# 邮件通知配置（可选）
SENDER_EMAIL=your_email@gmail.com
SENDER_PASSWORD=your_app_password

# Slack 通知配置（可选）
SLACK_WEBHOOK_URL=your_slack_webhook_url
```

### 3. 配置竞品信息

编辑 `config.json` 文件，添加要监控的竞品：

```json
{
  "monitoring": {
    "competitors": [
      {
        "name": "竞品A",
        "website": "https://example-competitor.com",
        "keywords": ["产品", "价格", "功能"],
        "check_interval_hours": 24
      }
    ]
  }
}
```

### 4. 运行监控

```bash
python main.py
```

## 配置说明

### LLM 配置

```json
"llm": {
  "provider": "openai",
  "model": "gpt-4",
  "temperature": 0.7,
  "max_tokens": 2000,
  "api_key_env": "OPENAI_API_KEY"
}
```

- `model`: 使用的模型（gpt-4, gpt-3.5-turbo 等）
- `temperature`: 生成温度（0-1）
- `max_tokens`: 最大 token 数

### 监控配置

```json
"monitoring": {
  "competitors": [...],
  "data_sources": {
    "web_scraping": true,
    "social_media": false,
    "news_api": false,
    "rss_feeds": false
  }
}
```

### 通知配置

```json
"notifications": {
  "enabled": true,
  "channels": ["email", "slack"]
}
```

支持的通知渠道：
- `email`: 邮件通知
- `slack`: Slack 通知

### 存储配置

```json
"storage": {
  "type": "json",
  "path": "data/monitoring_results.json",
  "backup_enabled": true,
  "retention_days": 30
}
```

## LangGraph 工作流

系统使用 LangGraph 构建了以下工作流：

```
开始
  ↓
抓取网站 (scrape_website)
  ↓
分析关键词 (analyze_keywords)
  ↓
对比变化 (compare_changes)
  ↓
生成洞察 (generate_insights)
  ↓
决定是否通知 (decide_notification)
  ↓
[条件分支]
  ├─→ 发送通知 (send_notification)
  └─→ 跳过
  ↓
保存结果 (save_results)
  ↓
结束
```

## 工具说明

### WebScrapingTool
网页抓取工具，支持：
- 自动提取标题和内容
- 提取页面链接
- 错误处理和重试

### KeywordAnalysisTool
关键词分析工具，提供：
- 关键词出现次数统计
- 相关性得分计算

### ComparisonTool
内容对比工具，检测：
- 标题变化
- 内容变化
- 相似度计算

### NotificationTool
通知工具，支持：
- 邮件通知
- Slack 通知
- 可扩展其他通知渠道

### DataStorageTool
数据存储工具，提供：
- JSON 格式存储
- 历史数据查询
- 快照管理

## 开发指南

### 添加新的监控工具

在 `src/tools/tools.py` 中创建新的工具类：

```python
class CustomTool:
    def process(self, data):
        # 实现你的逻辑
        pass
```

在 `get_tools()` 函数中注册：

```python
def get_tools(config: Dict) -> Dict:
    return {
        "custom_tool": CustomTool(),
        # ... 其他工具
    }
```

### 扩展工作流

在 `src/agents/graph.py` 中修改 `_build_graph()` 方法：

```python
def _build_graph(self) -> StateGraph:
    workflow = StateGraph(MonitoringState)

    # 添加新节点
    workflow.add_node("your_new_node", self.your_new_function)

    # 添加边
    workflow.add_edge("previous_node", "your_new_node")

    return workflow.compile()
```

## 定时任务

### 使用 cron（Linux/macOS）

```bash
# 每天上午 9 点运行
0 9 * * * cd /path/to/Competitor_Monitoring && python main.py
```

### 使用 Task Scheduler（Windows）

创建计划任务，设置触发器和操作即可。

## 故障排查

### 常见问题

1. **抓取失败**
   - 检查网络连接
   - 确认目标网站可访问
   - 某些网站可能需要登录或有反爬机制

2. **API 调用失败**
   - 检查 OpenAI API Key 是否正确
   - 确认账户有足够的额度
   - 检查网络是否能访问 OpenAI API

3. **通知发送失败**
   - 检查环境变量是否正确设置
   - 邮件通知需要正确的 SMTP 配置
   - Slack 通知需要有效的 Webhook URL

### 日志查看

查看日志文件获取详细错误信息：

```bash
tail -f logs/competitor_monitor.log
```

## 最佳实践

1. **合理设置监控频率**：避免过于频繁的请求
2. **使用代理**：对于敏感网站，考虑使用代理池
3. **数据备份**：定期备份监控数据
4. **关键词优化**：选择有代表性的关键词
5. **通知阈值**：设置合理的通知触发条件

## 扩展建议

- 添加更多数据源（社交媒体、新闻 API、RSS）
- 实现更复杂的内容分析（情感分析、主题提取）
- 添加 Web UI 界面
- 实现多语言支持
- 添加数据可视化功能
- 支持更多存储后端（数据库、云存储）

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交 GitHub Issue
- 发送邮件至：your-email@example.com
