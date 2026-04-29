# 架构详细说明

> 面向开发者和 AI coding 工具的架构参考文档。
> 设计决策背景见 [`docs/ADR/`](ADR/)。

---

## 1. 系统分层

```
┌─────────────────────────────────────────────────┐
│                    前端层                         │
│   React 19 + Vite 6 + Zustand 5                  │
│   ┌──────────────┐ ┌──────────────────────┐       │
│   │ A2UI 渲染器  │ │  高德地图展示层        │       │
│   │ (表单/组件)  │ │  Marker / Polyline    │       │
│   ├──────────────┤ │  路线图层 / POI标注   │       │
│   │ 行程时间线   │ │  图文并茂行程卡片      │       │
│   │ 编辑界面     │ └──────────────────────┘       │
│   └──────────────┘                                │
└──────────────────────┬──────────────────────────┘
                       │ SSE（GET /api/stream/{session_id}）
                       │ POST（/api/chat/{session_id}）
┌──────────────────────▼──────────────────────────┐
│                   后端层（FastAPI）               │
│   路由 / 认证（JWT）/ SSE 分发 / BackgroundTasks  │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│              LangGraph 编排层                     │
│                                                  │
│  ① 需求澄清 Agent                                │
│     → 生成 A2UI JSON → SSE 推送前端表单           │
│                  ↓ 需求确认                       │
│  ② 主编排 Supervisor                             │
│     ├── 信息收集子图（并行）                      │
│     │     ├── 内容 Agent + 动态 fork×N           │
│     │     └── 地点 Agent + 动态 fork×N           │
│     ├── 行程规划子图                             │
│     │     └── 行程 Agent（含 waypoints 坐标）     │
│     └── 预订子图（并行）                          │
│           ├── 航班 Agent                         │
│           ├── 火车 Agent                         │
│           └── 酒店 Agent                         │
│                  ↓                               │
│  ③ 行程编辑 Agent（按需）                        │
│  ④ 用户记忆总结 Agent（异步 BackgroundTask）      │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│                    数据层                         │
│   MySQL 8 + SQLAlchemy 2.x + Alembic             │
│   /tmp/awesome-trip-sessions/{session_id}/*.md   │
│   （Scratchpad 临时文件）                         │
└──────────────────────────────────────────────────┘
```

---

## 2. Agent 数据流

### 2.1 主流程时序

```
用户 → POST /api/chat/{session_id}
  ↓
FastAPI → 触发 clarification_graph.invoke()
  ↓
需求澄清 Agent → 生成 A2UI JSON
  ↓
SSE 推送 a2ui_update 事件 → 前端渲染表单
  ↓
用户填写提交 → POST /api/chat/{session_id}（携带表单数据）
  ↓（需求完整后）
主编排 Supervisor → 并行启动信息收集子图
  ├── 内容 Agent → 识别片区 → Send() 动态 fork N 个片区子 Agent
  │     每个片区子 Agent → Serper 搜索 → 写 scratchpad
  └── 地点 Agent → 识别片区 → Send() 动态 fork N 个片区子 Agent
        每个片区子 Agent → 高德 POI → 写 scratchpad
  ↓（收集完成）
行程 Agent → 读 scratchpad 摘要 → 生成含 waypoints 的每日 JSON
  ↓
SSE 推送 itinerary 事件 → 前端渲染行程 + 地图
  ↓（并行）
预订子图 → 航班/火车/酒店 Agent 并行搜索
  ↓
SSE 推送预订建议 → 前端展示跳转链接
```

### 2.2 异步流程

```
每次 POST /api/chat → FastAPI BackgroundTasks
  → 用户记忆总结 Agent（异步，不阻塞主流程）
    → 分析对话提炼偏好 → 写入 user_memories 表
    → 下次会话的 Agent 启动时读取注入 system prompt
```

---

## 3. 上下文管理三层

| 层级 | 机制 | 存储位置 | 用途 |
|---|---|---|---|
| **会话记忆** | raw 消息 + 压缩 summary | MySQL `agent_memories` | 对话历史压缩，可回溯 |
| **信息收集** | Scratchpad 文件（Manus 理念） | 本地 `/tmp/` + MySQL `agent_memories` | 搜索结果外部化，避免 context 爆炸 |
| **全局状态** | LangGraph checkpointer | MySQL `sessions.agent_state` | 节点状态持久化，支持断点续跑 |

#### Scratchpad 文件结构

```markdown
# {目的地} 内容收集

## 已收集
- 大理古城：步行游览，推荐下午时段...
- 洱海：骑行环湖路线约 130km...

## 待收集
- [ ] 苍山景区
- [ ] 双廊古镇
```

行程 Agent 只读取 `## 已收集` 部分（通过 `scratchpad.get_collected_summary()`），不消费原始搜索全文。

---

## 4. A2UI 协议集成

**A2UI v0.9**（Google 开源，Apache 2.0）核心流程：

```
Agent 输出 A2UI JSON
    ↓
FastAPI SSE 推送 a2ui_update 事件
    ↓
前端 A2UIRenderer 解析 JSON
    ↓
映射到 CATALOG 中的 React 组件渲染
    ↓
用户交互（填写/选择）
    ↓
POST /api/chat/{session_id}（携带 formValues）
```

安全机制：Agent 只能声明 CATALOG 中已注册的组件类型，未知 `type` 会被跳过并打 warning，不会执行任意代码。

当前 CATALOG 组件：

| 组件 | 用途 | 关键 props |
|---|---|---|
| `LocationInput` | 地点输入 | `label, field` |
| `DateRangePicker` | 日期范围 | `label, startField, endField` |
| `NumberStepper` | 人数步进 | `label, field, min, max` |
| `BudgetSlider` | 预算滑块 | `label, field, min, max, step` |
| `MultiSelect` | 偏好多选 | `label, field, options[]` |
| `ItineraryCard` | 行程卡片 | `day, date, waypoints[], schedule, meals` |
| `ItineraryMapView` | 地图路线 | `days[], activeDayIndex` |
| `BookingOption` | 预订选项 | `type, provider, detail, bookingUrl` |

---

## 5. 数据库表关系

```
users ──────────┬──── user_memories（跨会话偏好）
                │
                ├──── trips ────────┬──── sessions
                │                   ├──── itineraries
                │                   └──── bookings
                │
sessions ────── agent_memories（session 级别记忆）
logs（独立，session 可为 null）
```

---

## 6. 配置与密钥管理

所有密钥通过环境变量注入，参考 `.env.example`。

**必填 key**：`ANTHROPIC_API_KEY`、`DB_USER`、`DB_PASSWORD`、`SECRET_KEY`
**可选 key**：其他第三方 API key，为空时对应功能自动降级（见 `CLAUDE.md` §4.3）

**前端**：高德 JS Key 通过 `VITE_AMAP_JS_KEY` 注入，运行时动态插入 script 标签。

---

## 7. 动态 Fork 机制

信息收集子图使用 LangGraph `Send()` API 实现动态 fork：

```python
# content/agent.py
def fork_content_search(state: InfoCollectionState) -> list[Send]:
    return [
        Send("content_fork", {"zone_name": zone, ...})
        for zone in state["zones"]    # zones 由 LLM 动态识别
    ]
```

- `zones` 列表由内容 Agent 调用 LLM 分析目的地后动态生成
- 每个 zone 作为独立子 Agent 并行执行
- `InfoCollectionState` 中的 `content_results` 使用 `Annotated[list, operator.add]` 自动汇总并行结果

---

## 8. 日志与可观测性

| 层级 | 工具 | 内容 |
|---|---|---|
| Agent 内部 trace | LangSmith | 每个 LangGraph 节点的输入/输出/token/耗时，通过环境变量开启 |
| 业务日志 | Python logging + MySQL `logs` 表 | API 调用结果、错误告警、用户行为 |
| 任务进度 | `docs/TASKS.md` | 每个 Task 的状态、完成时间、commit hash |
| 架构决策 | `docs/ADR/` | 每个重要技术选型的背景和权衡 |
