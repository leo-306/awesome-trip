# ADR-004: 使用 Scratchpad 文件外部化信息收集上下文

**日期**：2026-04-28
**状态**：已采纳

## 背景

信息收集子图会产生大量搜索结果（多片区 × 多查询），若全部放入 LLM context 会导致 token 爆炸。

## 决策

采用 **Manus 文件系统理念**：搜索结果写入本地 scratchpad 文件，Agent 只读取摘要部分注入 context，原始数据持久化到 MySQL。

## 实现

```
/tmp/awesome-trip-sessions/{session_id}/
  content_agent.md    # 内容 Agent scratchpad
  location_agent.md   # 地点 Agent scratchpad
```

行程 Agent 通过 `scratchpad.get_collected_summary()` 只读取 `## 已收集` 部分。

## 权衡

| 方案 | 优点 | 缺点 |
|---|---|---|
| Scratchpad 文件 | 无限扩展、按需读取、原始数据可回溯 | 需要管理文件生命周期 |
| 全部放入 context | 简单直接 | token 成本爆炸、超过上下文窗口 |
| 向量数据库 | 语义检索 | 增加基础设施复杂度，早期 overkill |

## 理由

旅行规划的信息收集阶段结构化明确（按片区分类），scratchpad 的 Markdown 结构完全胜任，且原始数据同步写入 MySQL 保证可审计性。
