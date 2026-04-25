# 抖音全自动运营流水线 - 增强版 v1.1

## 任务目标
整合 douyin-agent + douyin-creator-tools，实现全自动：内容采集 → AI改写 → 封面自动生成 → 图文发布 → 评论导出 → 自动回复

## 2026-04-21 更新内容

### 1. 自动封面图生成
- 新增 `ensure_cover_image()` 函数
- 使用 PIL 库自动生成 1080x720 封面图
- 标题样式：深色背景 + 白色标题 + 蓝色标签线
- 无头图时自动创建，有头图时复用现有图片

### 2. 超时重试机制
- 新增 `run_node_with_retry()` 函数
- 最多重试 2 次（MAX_RETRIES=2）
- 每次重试间隔 5 秒
- 超时时间从 180s 延长到 240s

### 3. 修复导出和回复
- 移除了 `--headless` 参数
- 原因：douyin-creator-tools 需要登录态，有头模式才能正常工作
- 导出和回复现在使用 `--keep-open` 保持浏览器会话

### 4. 编码修复
- 日志输出使用 ASCII replace 避免 GBK 编码错误
- subprocess stdout/stderr 强制 UTF-8 解码

## 文件结构
```
D:\douyin\orchestrator\
├── douyin_full_orchestrator.py   # 主编排脚本 (v1.1)
├── make_cover.py                 # 独立封面生成脚本
├── run_pipeline.bat              # 启动脚本
└── README.md                     # 说明文档
```

## 使用方式

```bash
# 测试运行 (dry-run)
python D:\douyin\orchestrator\douyin_full_orchestrator.py --dry-run

# 正式运行
python D:\douyin\orchestrator\douyin_full_orchestrator.py
```

## 定时任务
- 每 3 小时自动执行 (cron job id: e2f2862e-7189-44ed-9ccf-073e231de061)

## 已测试功能
- ✅ 封面自动生成 (PIL)
- ✅ 编码 UTF-8 处理
- ✅ 日志 ASCII 安全输出
- ⚠️ 实际发布需要用户在浏览器中确认（Playwright 交互）
- ⚠️ 评论导出需要登录态（有头模式）

## 待优化
- 评论导出在无头模式下失败，需人工确认或使用已保存的登录态
- 批量回复需要检查实际成功率
- 考虑添加失败告警机制