# 任务看板 — awesome-trip

> **可观测 · 可审计 · 可回溯**
>
> 所有 AI coding 工具（Claude Code、Cursor、Windsurf 等）在执行任务时必须：
> 1. 开始 Task 前：将状态改为 `🔄 进行中`，提交本文件
> 2. 完成 Task 后：将状态改为 `✅ 完成`，记录时间和 commit hash，提交本文件
> 3. 遇到阻塞：将状态改为 `🚫 阻塞`，记录原因，提交本文件
>
> **TASKS.md 是项目的进度真相来源，每次状态变更必须有对应 commit。**

---

## 状态说明

| 图标 | 含义 |
|---|---|
| ⏳ | 待开始 |
| 🔄 | 进行中 |
| ✅ | 已完成 |
| 🚫 | 阻塞（记录原因） |
| ⏭️ | 已跳过（记录原因） |

---

## Plan 1：项目脚手架 + 配置管理 + 数据库 + 用户认证

**计划文件**：[`docs/superpowers/plans/2026-04-28-plan-1-scaffold-auth-db.md`](superpowers/plans/2026-04-28-plan-1-scaffold-auth-db.md)
**目标**：后端可启动，数据库已初始化，注册/登录接口测试通过，前端脚手架可运行

| Task | 描述 | 状态 | 完成时间 | Commit |
|---|---|---|---|---|
| P1-T1 | 后端项目初始化（requirements.txt, .env.example） | ✅ | 2026-04-29 | f23b365 |
| P1-T2 | 配置管理模块（pydantic-settings） | ✅ | 2026-04-29 | 81febfd |
| P1-T3 | 数据库模型（User/Trip/Session/AgentMemory/Log） | ✅ | 2026-04-29 | da13699 |
| P1-T4 | 用户认证（注册/登录/JWT/me 接口） | ✅ | 2026-04-29 | 671dca1 |
| P1-T5 | 前端脚手架（Vite + React + Zustand + axios） | ✅ | 2026-04-29 | 9d02d4e |
| P1-T6 | 联调验证（health + register + login curl 测试） | ✅ | 2026-04-29 | 9d02d4e |

---

## Plan 2：SSE 通信层 + A2UI 渲染器 + 需求澄清 Agent

**计划文件**：[`docs/superpowers/plans/2026-04-28-plan-2-sse-a2ui-clarification.md`](superpowers/plans/2026-04-28-plan-2-sse-a2ui-clarification.md)
**目标**：前端可收到 SSE 推送的 A2UI 表单并交互，需求澄清 Agent 测试通过

| Task | 描述 | 状态 | 完成时间 | Commit |
|---|---|---|---|---|
| P2-T1 | 新增后端依赖（sse-starlette, langgraph, langchain-anthropic） | ✅ | 2026-04-29 | 7381767 |
| P2-T2 | Session 服务 + Chat Schema | ✅ | 2026-04-29 | 1fbd0cc |
| P2-T3 | 需求澄清 Agent（state/prompts/nodes/graph） | ✅ | 2026-04-29 | 128fe98 |
| P2-T4 | SSE + Chat 路由（/api/stream, /api/chat） | ✅ | 2026-04-29 | 6f884e6 |
| P2-T5 | 前端 A2UI 渲染器 + 5 个 catalog 组件 + useSSE hook | ✅ | 2026-04-29 | 6274104 |
| P2-T6 | 端到端联调（表单渲染 → 填写 → 提交） | ✅ | 2026-04-29 | 99b2ae7 |

---

## Plan 3：信息收集子图（内容/地点 Agent + 动态 Fork + Scratchpad）

**计划文件**：[`docs/superpowers/plans/2026-04-28-plan-3-info-collection.md`](superpowers/plans/2026-04-28-plan-3-info-collection.md)
**目标**：信息收集子图可运行，scratchpad 有数据写入，动态 fork 测试通过

| Task | 描述 | 状态 | 完成时间 | Commit |
|---|---|---|---|---|
| P3-T1 | 新增依赖（httpx, aiofiles） | ✅ | 2026-04-29 | 4c92caf |
| P3-T2 | Scratchpad 管理器 | ✅ | 2026-04-29 | 22c9319 |
| P3-T3 | Serper 搜索服务 | ✅ | 2026-04-29 | 57a0b43 |
| P3-T4 | 高德 POI 服务 | ✅ | 2026-04-29 | 0ab66d9 |
| P3-T5 | AgentMemory 持久化服务 | ✅ | 2026-04-29 | 07937a2 |
| P3-T6 | 内容 Agent + 动态 fork | ✅ | 2026-04-29 | — |
| P3-T7 | 地点 Agent + 动态 fork | ✅ | 2026-04-29 | — |
| P3-T8 | 信息收集子图组装 | ✅ | 2026-04-29 | — |
| P3-T9 | 接入主 Supervisor | ✅ | 2026-04-29 | — |
| P3-T10 | 全量测试 + 冒烟测试 | ✅ | 2026-04-29 | 02414b8 |

---

## Plan 4：行程规划 Agent + 高德地图路线展示 + 行程编辑 Agent

**计划文件**：[`docs/superpowers/plans/2026-04-28-plan-4-itinerary-map-edit.md`](superpowers/plans/2026-04-28-plan-4-itinerary-map-edit.md)
**目标**：行程 JSON 含 waypoints，前端地图正确渲染 Marker+Polyline，编辑 Agent 测试通过

| Task | 描述 | 状态 | 完成时间 | Commit |
|---|---|---|---|---|
| P4-T1 | 行程持久化服务（ItineraryStore） | ✅ | 2026-04-29 | — |
| P4-T2 | 行程规划 Agent（state/prompts/nodes/graph） | ✅ | 2026-04-29 | — |
| P4-T3 | 行程 API（GET /api/trips/{id}/itinerary） | ✅ | 2026-04-29 | — |
| P4-T4 | 行程编辑 Agent（state/nodes/graph） | ✅ | 2026-04-29 | — |
| P4-T5 | 前端 ItineraryCard + ItineraryMapView + itineraryStore | ✅ | 2026-04-29 | 5ad7e6e |
| P4-T6 | 全量测试验证 | ✅ | 2026-04-29 | — |

---

## Plan 5：预订子图 + 用户记忆总结 Agent + LangSmith

**计划文件**：[`docs/superpowers/plans/2026-04-28-plan-5-booking-memory-langsmith.md`](superpowers/plans/2026-04-28-plan-5-booking-memory-langsmith.md)
**目标**：全链路端到端跑通，LangSmith trace 可见，用户偏好跨会话生效

| Task | 描述 | 状态 | 完成时间 | Commit |
|---|---|---|---|---|
| P5-T1 | 预订持久化服务（BookingStore） | ✅ | 2026-04-29 | f8477db |
| P5-T2 | 航班 Agent（搜索聚合 + 跳转链接） | ✅ | 2026-04-29 | 770e677 |
| P5-T3 | 火车 Agent（12306 搜索 + 跳转） | ✅ | 2026-04-29 | 48952a0 |
| P5-T4 | 酒店 Agent（携程/飞猪搜索 + 跳转） | ✅ | 2026-04-29 | 2e4265b |
| P5-T5 | 预订子图组装（三者并行） | ✅ | 2026-04-29 | 8b67d86 |
| P5-T6 | 预订 API（GET bookings + PATCH confirm） | ✅ | 2026-04-29 | 0a1c086 |
| P5-T7 | 用户记忆总结 Agent（异步 BackgroundTasks） | ✅ | 2026-04-29 | e764669 |
| P5-T8 | LangSmith tracing 接入 | ✅ | 2026-04-29 | 72d5381 |
| P5-T9 | Supervisor 接入完整子图 | ✅ | 2026-04-29 | 3d488ce |
| P5-T10 | 全链路端到端测试 | ✅ | 2026-04-29 | — |

---

## 变更日志

> 每次状态更新后在此追加一条记录，格式：`YYYY-MM-DD HH:MM | 操作者 | Task ID | 变更内容 | Commit`

| 时间 | 操作者 | Task | 变更 | Commit |
|---|---|---|---|---|
| 2026-04-28 | Claude | — | 初始化任务看板 | — |
| 2026-04-29 | Claude | P1-T1~T6 | Plan 1 全部完成，11 tests passed，app import 正常 | 9d02d4e |
| 2026-04-29 | Claude | P2-T1~T6 | Plan 2 全部完成，18 tests passed，前端 build 无报错 | 99b2ae7 |
| 2026-04-29 | Claude | P3-T1~T10 | Plan 3 全部完成，33 tests passed，bcrypt 兼容性修复 | 02414b8 |
| 2026-04-29 | Claude | P4-T1~T6 | Plan 4 全部完成，43 tests passed，前端 build 无报错 | 5ad7e6e |
| 2026-04-29 | Claude | P5-T1~T10 | Plan 5 全部完成，57 tests passed | 3d488ce |

---

## 阻塞记录

> 记录所有遇到的阻塞问题，供后续工具参考解决方案

| 时间 | Task | 阻塞原因 | 解决方案 | 解决时间 |
|---|---|---|---|---|
| — | — | — | — | — |
