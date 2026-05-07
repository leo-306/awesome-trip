# awesome-trip

一个面向国内用户的旅行规划 Agent Web 应用。用户通过对话 + A2UI 交互表单描述需求，多 Agent 并行规划行程，生成含高德地图路线的完整旅行方案。

---

## AI Coding 工具快速上手

**如果你是 AI coding 工具（Claude Code、Cursor、Windsurf 等），请先阅读：**

1. [`CLAUDE.md`](CLAUDE.md) — 架构约定、编码规范、禁止事项（**必读**）
2. [`docs/TASKS.md`](docs/TASKS.md) — 当前任务进度看板（开始前检查状态）
3. [`docs/superpowers/specs/2026-04-28-travel-agent-design.md`](docs/superpowers/specs/2026-04-28-travel-agent-design.md) — 完整设计文档
4. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — 架构详细说明

---

## 功能概览

- **需求澄清**：通过 A2UI 动态表单收集出发地、目的地、日期、人数、预算、偏好，无需用户从零描述
- **内容搜索**：Google 搜索 + 马蜂窝/穷游/大众点评聚合旅游攻略，支持按片区动态并行搜索
- **地图规划**：高德地图 POI 查询，行程含通行点坐标，前端渲染 Marker + Polyline 路线
- **行程生成**：AI 生成图文并茂的每日行程，按天切换地图路线
- **预订建议**：航班/高铁/酒店搜索聚合，跳转第三方购票平台
- **行程编辑**：自然语言修改行程，A2UI 增量更新
- **用户记忆**：跨会话提炼偏好习惯，个性化推荐

---

## 技术栈

| 层级 | 技术 |
|---|---|
| 后端 | Python 3.12 + FastAPI |
| Agent 编排 | LangGraph 0.2.x |
| LLM | Claude（Anthropic） |
| 数据库 | MySQL 8 + SQLAlchemy 2.x + Alembic |
| 实时推送 | SSE（Server-Sent Events） |
| UI 协议 | A2UI v0.9（Google 开源） |
| 前端 | React 19 + Vite 6 + Zustand 5 + TypeScript |
| 地图 | 高德地图 JS API 2.0 |
| 监控 | LangSmith（可选） |

---

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 20+
- MySQL 8.x
- 高德地图开发者账号（免费）
- Anthropic API Key

### 后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # 填入你的 API Key 和数据库配置
alembic upgrade head           # 初始化数据库表
uvicorn api.main:app --reload --port 8000
```

### 前端

```bash
cd frontend
npm install
cp .env.example .env           # 填入高德 JS Key
npm run dev                    # http://localhost:5173
```

---

## 项目结构

```
awesome-trip/
├── CLAUDE.md               # AI 工具工作指引（必读）
├── CONTRIBUTING.md         # 贡献规范
├── backend/                # FastAPI + LangGraph 后端
│   ├── .env.example
│   ├── agents/             # LangGraph Agent 定义
│   ├── api/                # FastAPI 路由
│   ├── config/             # 配置管理
│   ├── db/                 # 数据库模型
│   ├── services/           # 业务服务层
│   └── tests/              # pytest 测试
├── frontend/               # React + Vite 前端
│   └── src/
│       ├── components/a2ui/# A2UI 渲染器 + 组件库
│       ├── store/          # Zustand 状态管理
│       └── pages/          # 页面组件
└── docs/
    ├── TASKS.md            # 任务进度看板
    ├── ARCHITECTURE.md     # 架构详细说明
    ├── ADR/                # 架构决策记录
    └── superpowers/
        ├── specs/          # 设计文档
        └── plans/          # 分阶段实现计划
```

---

## 实现计划

项目分 5 个阶段实现，每阶段独立可测试：

| 阶段 | 内容 | 状态 |
|---|---|---|
| Plan 1 | 脚手架 + 配置 + 数据库 + 认证 | ⏳ 待开始 |
| Plan 2 | SSE + A2UI + 需求澄清 Agent | ⏳ 待开始 |
| Plan 3 | 信息收集子图 + 动态 Fork | ⏳ 待开始 |
| Plan 4 | 行程规划 + 地图展示 + 编辑 | ⏳ 待开始 |
| Plan 5 | 预订子图 + 用户记忆 + LangSmith | ⏳ 待开始 |

当前进度详见 [`docs/TASKS.md`](docs/TASKS.md)。

---

## 贡献

见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

## 开源协议

MIT License
