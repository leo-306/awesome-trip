# ADR-001: 选择 LangGraph 作为 Agent 编排框架

**日期**：2026-04-28
**状态**：已采纳

## 背景

需要编排多个 Agent（需求澄清、信息收集、行程规划、预订、编辑），且信息收集子图需要动态并行 fork。

## 决策

使用 **LangGraph 0.2.x**。

## 权衡

| 方案 | 优点 | 缺点 |
|---|---|---|
| LangGraph | 状态机成熟、Send() 动态 fork、LangSmith 可视化、checkpointing | 学习曲线陡 |
| Claude Agent SDK | 轻量、与 Claude 原生集成 | 多 Agent 编排能力弱，复杂图需自己实现 |
| 自定义编排 | 完全可控 | 维护成本高，重复造轮子 |

## 理由

项目会逐渐复杂，LangGraph 的 subgraph + Send() 动态 fork 是核心需求，且 LangSmith 调试工具成熟。学习成本是一次性投入。
