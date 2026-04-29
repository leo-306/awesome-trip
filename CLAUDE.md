# CLAUDE.md — AI Coding Agent 工作指引

> 本文件面向所有 AI coding 工具（Claude Code、Cursor、Windsurf、Copilot 等）。
> 开始任何任务前，**必须完整阅读本文件**。

---

## 1. 项目定位

**awesome-trip** 是一个面向国内用户的旅行规划 Agent Web 应用。
核心交互：用户通过对话 + A2UI 交互表单描述需求 → 多 Agent 并行规划 → 生成含地图路线的完整行程。

详细设计见：[`docs/superpowers/specs/2026-04-28-travel-agent-design.md`](docs/superpowers/specs/2026-04-28-travel-agent-design.md)

---

## 2. 技术栈（不可随意替换）

| 层级 | 技术 | 版本约束 |
|---|---|---|
| 后端语言 | Python | 3.12+ |
| 后端框架 | FastAPI | 0.115.x |
| Agent 编排 | LangGraph | 0.2.x |
| LLM | Claude（Anthropic） | claude-opus-4-5 / claude-haiku-4-5 |
| 数据库 | MySQL | 8.x |
| ORM | SQLAlchemy 2.x + Alembic | — |
| 配置管理 | pydantic-settings | — |
| 实时推送 | SSE（sse-starlette） | 不用 WebSocket |
| UI 协议 | A2UI v0.9 | Google 开源标准 |
| 前端框架 | React 19 + Vite 6 | — |
| 前端状态 | Zustand 5 | — |
| 地图 | 高德地图 JS API 2.0 | — |
| Agent 调试 | LangSmith | 可选，env 控制 |

**禁止**：不得引入 WebSocket、GraphQL、Redux、非 Anthropic 的 LLM 调用（除非在配置中明确标注备用）。

---

## 3. 目录结构

```
awesome-trip/
├── CLAUDE.md               # 本文件（AI 工具必读）
├── CONTRIBUTING.md         # 贡献规范
├── README.md               # 项目概览
├── .gitignore
├── backend/
│   ├── .env.example        # 配置模板（提交到 git）
│   ├── .env                # 真实配置（gitignore，绝不提交）
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/            # 数据库迁移文件
│   ├── config/
│   │   └── settings.py     # 唯一配置读取入口
│   ├── db/
│   │   ├── base.py         # SQLAlchemy engine + session + Base
│   │   └── models/         # ORM 模型
│   ├── api/
│   │   ├── main.py         # FastAPI app 入口
│   │   ├── deps.py         # 依赖注入（get_db, get_current_user）
│   │   └── routes/         # 路由模块
│   ├── agents/             # LangGraph Agent 定义
│   │   ├── clarification/  # 需求澄清 Agent
│   │   ├── supervisor/     # 主编排 Supervisor
│   │   ├── info_collection/# 信息收集子图
│   │   ├── itinerary/      # 行程规划 Agent
│   │   ├── editor/         # 行程编辑 Agent
│   │   ├── booking/        # 预订子图（航班/火车/酒店）
│   │   ├── user_memory/    # 用户记忆总结 Agent（异步）
│   │   └── scratchpad/     # Scratchpad 管理器
│   ├── schemas/            # Pydantic request/response schema
│   ├── services/           # 业务服务层（无 LangGraph 依赖）
│   └── tests/              # pytest 测试
└── frontend/
    ├── .env.example
    ├── .env                # gitignore
    ├── src/
    │   ├── api/client.ts   # axios 实例
    │   ├── store/          # Zustand store
    │   ├── components/
    │   │   └── a2ui/       # A2UI 渲染器 + catalog 组件
    │   ├── hooks/          # useSSE 等
    │   └── pages/          # 页面组件
    └── docs/
        ├── ARCHITECTURE.md # 架构详细说明
        ├── TASKS.md        # 任务进度看板（可观测/可审计）
        ├── ADR/            # 架构决策记录
        └── superpowers/
            ├── specs/      # 设计文档
            └── plans/      # 实现计划
```

---

## 4. 核心架构约定

### 4.1 Agent 编写规范

每个 Agent 必须包含以下文件，职责严格分离：

```
agents/{name}/
  state.py    # TypedDict 定义，唯一真相来源
  nodes.py    # 节点函数，纯函数，可单独测试
  prompts.py  # prompt 模板，字符串常量
  graph.py    # LangGraph 图定义 + compile()
```

**禁止**：不得在 `nodes.py` 中直接导入 `graph.py`，避免循环依赖。

### 4.2 配置读取规范

所有配置必须通过 `config/settings.py` 的 `get_settings()` 读取：

```python
from config.settings import get_settings
settings = get_settings()
key = settings.serper_api_key
```

**禁止**：不得直接 `os.environ.get("KEY")`，不得硬编码任何 key 或 URL。

### 4.3 可选 API Key 降级规范

key 为空时，对应功能必须优雅降级，不得抛异常：

```python
async def search(self, query: str) -> list[dict]:
    if not self.api_key:
        return []   # 降级返回空，上层自行处理
    ...
```

### 4.4 数据库操作规范

- 所有 DB 操作通过 `services/` 层封装，Agent 节点不直接操作 DB
- `get_db()` 依赖注入只用于 API 路由层
- Agent 需要 DB 时，由路由层调用 service，将结果作为 state 传入 Agent

### 4.5 SSE 事件规范

后端推送的所有 SSE 事件必须符合以下结构：

```json
{
  "event": "a2ui_update | agent_status | itinerary | error",
  "data": {}
}
```

前端只消费 `event` 字段做分发，新增事件类型需同步更新前端 `chatStore.ts` 的 `handleSSEEvent`。

### 4.6 A2UI 组件规范

- 所有 A2UI 组件必须注册到 `frontend/src/components/a2ui/A2UIRenderer.tsx` 的 `CATALOG`
- Agent 只能生成 CATALOG 中已存在的组件类型，新增组件需先在前端实现再在 prompt 中声明
- 组件 props 必须与 catalog 定义完全一致

### 4.7 Scratchpad 规范

信息收集 Agent 的中间结果必须写入 scratchpad 文件，不得直接传入 LLM context：

```python
from agents.scratchpad.manager import scratchpad
scratchpad.append(session_id, "content_agent", summary)
```

行程 Agent 只读取 `scratchpad.get_collected_summary()` 摘要部分。

---

## 5. 测试规范（TDD，不可跳过）

**每个功能必须先写测试，再写实现。**

```
写失败测试 → 运行确认失败 → 写最小实现 → 运行确认通过 → 提交
```

- 测试文件：`backend/tests/test_{module_name}.py`
- 外部 API（LLM/HTTP）必须 mock，不得在测试中发起真实网络请求
- 每个 Task 结束前必须运行 `pytest tests/test_{module}.py -v` 确认通过
- 全量测试：`cd backend && pytest -v --tb=short`

---

## 6. Git 规范

### 分支命名
```
feature/{功能名}     # 新功能
fix/{bug描述}        # bug 修复
docs/{文档名}        # 文档更新
chore/{杂项}         # 构建/配置
```

### Commit 格式（Conventional Commits）
```
feat: add clarification agent with A2UI form generation
fix: handle empty scratchpad in itinerary agent
docs: update architecture diagram
chore: add httpx dependency
test: add booking store unit tests
```

### 提交粒度
- 每个 Task 完成后立即提交，不要积累多个 Task 一起提交
- 提交前必须运行相关测试确认通过

---

## 7. 任务追踪（可观测/可审计/可回溯）

所有任务进度记录在 **`docs/TASKS.md`**：

- 每开始一个 Task → 将状态改为 `🔄 进行中`
- 每完成一个 Task → 将状态改为 `✅ 完成`，记录完成时间和 commit hash
- 遇到阻塞 → 将状态改为 `🚫 阻塞`，记录阻塞原因

**每次修改 TASKS.md 后必须提交**，保证进度可追溯。

---

## 8. 实现计划索引

按顺序执行，每个 Plan 都是独立可测试的交付单元：

| 顺序 | 计划文件 | 内容 | 状态 |
|---|---|---|---|
| 1 | [`plans/2026-04-28-plan-1-scaffold-auth-db.md`](superpowers/plans/2026-04-28-plan-1-scaffold-auth-db.md) | 脚手架 + 配置 + 数据库 + 认证 | ⏳ 待开始 |
| 2 | [`plans/2026-04-28-plan-2-sse-a2ui-clarification.md`](superpowers/plans/2026-04-28-plan-2-sse-a2ui-clarification.md) | SSE + A2UI + 需求澄清 Agent | ⏳ 待开始 |
| 3 | [`plans/2026-04-28-plan-3-info-collection.md`](superpowers/plans/2026-04-28-plan-3-info-collection.md) | 信息收集子图 + 动态 Fork | ⏳ 待开始 |
| 4 | [`plans/2026-04-28-plan-4-itinerary-map-edit.md`](superpowers/plans/2026-04-28-plan-4-itinerary-map-edit.md) | 行程规划 + 地图展示 + 编辑 | ⏳ 待开始 |
| 5 | [`plans/2026-04-28-plan-5-booking-memory-langsmith.md`](superpowers/plans/2026-04-28-plan-5-booking-memory-langsmith.md) | 预订子图 + 用户记忆 + LangSmith | ⏳ 待开始 |

---

## 9. Git Worktree 规范

Worktree 目录统一放置在：`~/.claude/worktrees/awesome-trip/`

```bash
# 创建新 worktree
git worktree add ~/.claude/worktrees/awesome-trip/{branch-name} -b {branch-name}

# 列出所有 worktree
git worktree list

# 删除 worktree
git worktree remove ~/.claude/worktrees/awesome-trip/{branch-name}
```

---

## 10. 开发环境启动

```bash
# 后端
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # 填入真实 key
alembic upgrade head
uvicorn api.main:app --reload --port 8000

# 前端
cd frontend
npm install
cp .env.example .env   # 填入高德 JS key
npm run dev            # http://localhost:5173
```

---

## 11. 禁止事项（Red Lines）

- ❌ 不得提交 `.env` 文件
- ❌ 不得硬编码任何 API Key、密码、密钥
- ❌ 不得跳过测试直接实现功能
- ❌ 不得在未注册到 A2UI catalog 前让 Agent 生成该组件
- ❌ 不得使用 WebSocket（统一用 SSE）
- ❌ 不得直接在 Agent 节点中操作数据库
- ❌ 不得在测试中发起真实 HTTP 请求（必须 mock）
- ❌ 不得一次性提交多个 Task 的代码（保持提交粒度）
