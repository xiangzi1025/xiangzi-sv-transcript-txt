# Task Plan: 自动分片功能实现

## Goal
实现当音频/视频时长超过 10 分钟时，自动启用分片转写模式。

## Current Phase
Phase 3

## Phases

### Phase 1: 需求分析
- [x] 理解用户意图：长视频自动分片
- [x] 确定分片时长：固定 10 分钟
- [x] 确定输出方式：合并成一个文件
- [x] 创建设计文档 docs/plans/2026-03-20-auto-split-design.md
- **Status:** complete

### Phase 2: 实现计划
- [x] 确定需要修改的代码位置
- [x] 规划修改逻辑
- **Status:** complete

### Phase 3: 代码实现
- [x] 修改 audio_to_text.py (skill 目录)
- [x] 修改 audio_to_text.py (项目目录)
- [x] 增加自动检测时长逻辑
- **Status:** complete

### Phase 4: 测试验证
- [ ] 测试短音频（<10分钟）- 无需分片
- [ ] 测试长音频（>10分钟）- 自动分片
- [ ] 验证时间戳连续性
- **Status:** pending

## 修改内容

1. **自动检测逻辑**：在 `main()` 函数中增加时长检测
   - 如果 `split_duration == 0`（用户未指定）
   - 获取文件时长
   - 时长 > 600 秒（10分钟）时，自动设置 `split_duration=10` 和 `merge_output=True`

2. **分片范围扩大**：视频和音频都支持分片
   - 原逻辑：只对视频分片
   - 新逻辑：只要 `split_duration > 0` 就分片

## Decisions Made

| Decision | Rationale |
|----------|-----------|
| 固定 10 分钟分片 | 简化逻辑，无需额外配置 |
| 自动合并输出 | 用户体验更好，无需手动指定 |
| 保留原有参数 | 向后兼容，用户可覆盖自动检测 |
