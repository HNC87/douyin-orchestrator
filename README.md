# 抖音全自动运营系统 - 整合部署完成

## 目标
将 douyin-agent 和 douyin-creator-tools 两个仓库整合，实现全自动抖音账号运营：
内容采集 → AI改写 → 图文文章发布 → 图文动态发布 → 评论导出 → AI批量回复

## 两个仓库定位

| 仓库 | 职责 | 技术栈 |
|------|------|--------|
| douyin-agent (D:\douyin\douyin-agent-master) | 热榜监控、ASR提取、AI分析改写 | Python FastAPI + Vue3 |
| douyin-creator-tools (C:\Users\Administrator\.openclaw\douyin-creator-tools) | 浏览器自动化发布图文、评论管理 | Node.js + Playwright |

## 整合架构

```
[热榜监控] → [ASR提取文案] → [AI改写脚本] → [发布图文文章] → [发布图文动态]
                                                       ↓
                                              [导出未回复评论]
                                                       ↓
                                              [AI规则引擎生成回复]
                                                       ↓
                                              [批量回复评论]
                                                       ↓
                                              [评论入库分析反馈到关键词]
```

## 部署文件

- 编排脚本：`D:\douyin\orchestrator\douyin_full_orchestrator.py`
- 启动脚本：`D:\douyin\orchestrator\run_pipeline.bat`
- douyin-agent 后端：`D:\douyin\douyin-agent-master\backend` (port 8080)
- douyin-agent 前端：`D:\douyin\douyin-agent-master\frontend` (port 5173)
- douyin-creator-tools：`C:\Users\Administrator\.openclaw\douyin-creator-tools`
- 数据库：`D:\douyin\douyin-agent-master\backend\app\chatgroup.db`

## 定时任务

- 每3小时自动运行一次流水线（cron job id: e2f2862e-7189-44ed-9ccf-073e231de061）
- 也可直接运行：`python D:\douyin\orchestrator\douyin_full_orchestrator.py`
- 测试模式：`python D:\douyin\orchestrator\douyin_full_orchestrator.py --dry-run`

## 使用流程

1. **首次设置**：
   - douyin-agent: 访问 http://localhost:5173 配置关键词监控任务
   - douyin-creator-tools: 已在 Playwright profile 中登录（无需重登）

2. **日常运营**：
   - douyin-agent 自动抓取热榜 → AI改写
   - 编排器自动将改写内容发布为图文文章和图文动态
   - 自动导出未回复评论并批量回复

3. **数据库已有内容**：
   - Item 28: "DeepSeek冷漠的原因"，563字改写，评分49394
   - 共50条监控记录，2条改写草稿

## 当前状态

- 后端服务 (8080): 运行中 ✅
- 前端服务 (5173): 运行中 ✅
- douyin-creator-tools: 已安装，Playwright已登录 ✅
- 定时任务: 每3小时自动触发 ✅

## 关键脚本逻辑

- `get_items()`: 从 SQLite 取每条item最新非空改写草稿（MAX draft id）
- `publish_article()`: 生成 article.json → 调用 publish-douyin-article.mjs
- `publish_imagetext()`: 生成 imagetext.json → 调用 publish-douyin-imagetext.mjs
- `export_comments()`: 导出未回复评论 JSON
- `build_reply_plan()`: 规则引擎生成回复（问/谢/质疑/关注/默认5类）
- `reply_comments()`: 调用 reply-douyin-comments.mjs 批量回复
