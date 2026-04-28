# 旅行规划 Agent 应用设计文档

**日期**：2026-04-28  
**项目**：awesome-trip  
**分支**：feature/agent-design

---

## 1. 项目概述

面向国内用户的旅行规划 Agent Web 应用。用户通过对话式交互描述旅行需求，系统通过多 Agent 协作自动收集信息、规划行程、查询预订资源，最终生成可编辑的完整旅行方案。

---

## 2. 技术栈

| 层级 | 技术 |
|---|---|
| 前端 | React + Vite + Zustand（最新版） |
| 后端 | Python + FastAPI |
| Agent 编排 | LangGraph |
| 交互协议 | A2UI v0.9（Google 开放标准） |
| 数据库 | MySQL |
| 地图 | 高德地图开放平台（JS SDK + API） |
| Agent 调试 | LangSmith |
| 实时推送 | SSE（Server-Sent Events） |

---

## 3. 整体架构

### 3.1 系统分层

```
┌─────────────────────────────────────────────────┐
│                    前端层                         │
│   React + Vite + Zustand                         │
│   ┌──────────────┐ ┌──────────────────────┐       │
│   │ A2UI 渲染器  │ │  高德地图展示层        │       │
│   │ (表单/组件)  │ │  Marker / Polyline    │       │
│   ├──────────────┤ │  路线图层 / POI标注   │       │
│   │ 行程时间线   │ │  图文并茂行程卡片      │       │
│   │ 编辑界面     │ └──────────────────────┘       │
│   └──────────────┘                                │
└──────────────────────┬──────────────────────────┘
                       │ SSE（流式推送）
                       │ POST（用户操作）
┌──────────────────────▼──────────────────────────┐
│                   后端层（FastAPI）               │
│   会话管理 / A2UI 消息路由 / 用户认证             │
│   BackgroundTasks（用户记忆异步任务）             │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│              LangGraph 编排层                     │
│                                                  │
│  ① 需求澄清 Agent                                │
│     └── 生成 A2UI JSON → SSE → 前端渲染表单      │
│                  ↓ 需求确认                       │
│  ② 主编排 Agent（Supervisor）                    │
│     ├── 信息收集子图（并行）                      │
│     │     ├── 内容 Agent（Google/马蜂窝/穷游）   │
│     │     │     └── [动态fork] 片区子Agent×N    │
│     │     └── 地点 Agent（高德 POI）             │
│     │           └── [动态fork] 片区子Agent×N    │
│     ├── 规划子图                                 │
│     │     └── 行程 Agent（生成每日行程表+坐标）   │
│     └── 预订子图（并行）                          │
│           ├── 航班 Agent（航班管家/飞常准）       │
│           ├── 火车 Agent（12306-MCP）            │
│           └── 酒店 Agent（携程/飞猪）            │
│                  ↓                               │
│  ③ 行程编辑 Agent（按需触发）                    │
│     └── 接收修改指令 → A2UI 增量更新             │
│                                                  │
│  ④ 用户记忆总结 Agent（异步，不在主流程）         │
│     └── 每次用户提问后 BackgroundTask 触发        │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│                    数据层                         │
│   MySQL                                          │
│   users / trips / sessions / agent_memories     │
│   user_memories / itineraries / bookings / logs │
└──────────────────────────────────────────────────┘
```

### 3.2 通信协议

- **SSE**：后端向前端单向流式推送，事件类型：
  - `a2ui_update`：A2UI 组件更新（表单/行程）
  - `agent_status`：Agent 执行进度
  - `itinerary`：行程数据
  - `error`：错误信息
- **POST /api/chat/{session_id}**：用户操作（表单提交、修改指令）
- **GET /api/stream/{session_id}**：建立 SSE 连接

---

## 4. Agent 详细设计

### 4.1 需求澄清 Agent

**职责**：通过 A2UI 交互表单收集旅行需求，避免用户从零描述。

**A2UI 表单字段**：出发地、目的地、出发日期、返回日期、出行人数、预算范围、出行偏好（多选：自然/文化/美食/休闲）

**流程**：生成 A2UI JSON → SSE 推送前端渲染 → 用户填写提交 → 信息不足则循环追问 → 需求完整后触发主编排 Agent

### 4.2 主编排 Agent（Supervisor）

**职责**：管理全局 LangGraph 状态，按顺序协调子图执行，写入 trips 表和 sessions 表。

**执行顺序**：信息收集子图（并行）→ 规划子图 → 预订子图（并行）

### 4.3 信息收集子图（并行）

#### 内容 Agent + 动态 fork
- 数据源：Google Search（Serper API）、马蜂窝、穷游、大众点评
- 小红书/抖音：搜索摘要链接，不直接抓取内容（规避法律风险）
- **动态 fork 机制**：Agent 分析目的地后，若识别出多个独立片区（如"大理古城 + 洱海 + 苍山"），自动通过 LangGraph `Send()` API fork 出 N 个片区子 Agent 并行搜索，各子 Agent 结果汇总回内容 Agent 后统一写入 scratchpad
- fork 决策由内容 Agent 自主判断，无需主编排介入
- 输出写入 scratchpad 文件（见第 6 节）

#### 地点 Agent + 动态 fork
- 数据源：高德地图 POI 搜索 API
- **动态 fork 机制**：同内容 Agent，按片区并行查询 POI，子 Agent 各自负责一个片区的坐标/分类/评分，汇总后写入 scratchpad
- 输出：景点坐标序列（用于前端路线绘制）、分类、评分

### 4.4 行程 Agent

**职责**：读取信息收集子图的 scratchpad 摘要，结合用户需求生成每日结构化行程表，并携带地图渲染所需的坐标数据。

**输出格式**：JSON，按天拆分，每天包含：
- 上午/下午/晚上的活动（含 POI 名称、描述、图片 URL）
- 推荐餐厅
- 交通方式
- `waypoints`：当天通行点坐标序列 `[{name, lng, lat, type}, ...]`，供前端高德地图绘制 Marker + Polyline 路线

```json
{
  "day": 1,
  "date": "2026-05-01",
  "waypoints": [
    {"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "attraction"},
    {"name": "洋人街", "lng": 100.161, "lat": 25.694, "type": "food"},
    {"name": "苍山索道", "lng": 100.103, "lat": 25.702, "type": "attraction"}
  ],
  "schedule": {
    "morning": {...},
    "afternoon": {...},
    "evening": {...}
  }
}
```

### 4.5 预订子图（并行）

#### 航班 Agent
- 数据源：航班管家 API / 飞常准 API（航班动态、延误查询）
- 早期：Google 搜索聚合 + 跳转去哪儿/携程购票
- 中期：申请携程机票分销合作

#### 火车 Agent
- 数据源：12306-MCP（基于 MCP 协议，支持余票/时刻/车次查询）
- 预订：跳转 12306 官网或飞猪

#### 酒店 Agent
- 数据源：携程开放平台 API / 飞猪开放平台 API
- 早期：搜索模拟推荐 + 跳转第三方购票
- 中期：申请直连 API（需企业资质）

### 4.6 行程编辑 Agent

**职责**：接收用户对已生成行程的修改指令，局部更新行程内容。

**机制**：利用 A2UI v0.9 `updateComponents` 增量更新，不重新渲染整个页面。LangGraph checkpointing 保存修改历史。

### 4.7 用户记忆总结 Agent（异步）

**触发**：用户每次 POST 请求后，FastAPI `BackgroundTasks` 异步执行，不阻塞主流程。

**职责**：分析本次对话内容，结合历史 `user_memories`，提炼更新用户偏好、习惯、禁忌。

**示例提炼内容**：偏好靠窗座位、不吃辣、喜欢小众景点、预算偏高端。

**注入时机**：需求澄清 Agent 和行程 Agent 启动时，读取该用户的 `user_memories` 注入 system prompt，实现跨会话个性化。

```python
@app.post("/api/chat/{session_id}")
async def chat(session_id: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(run_user_memory_agent, session_id, user_id)
    return await run_main_graph(session_id)
```

---

## 5. A2UI 集成方案

使用 **A2UI v0.9** 规范（Google 开源，Apache 2.0）。

**核心机制**：
- Agent 输出声明式 JSON，描述 UI 组件
- 前端维护组件 catalog（预注册的可信组件列表）
- A2UI 渲染器解析 JSON，映射到 catalog 中的具体 React 组件
- 安全性：Agent 只能请求 catalog 中已注册的组件，防止 UI 注入

**前端组件 catalog**（初期）：
- `DateRangePicker`：日期范围选择
- `LocationInput`：地点输入（集成高德地址搜索）
- `NumberStepper`：人数选择
- `BudgetSlider`：预算范围滑块
- `MultiSelect`：偏好多选
- `ItineraryCard`：行程卡片（含景点图片、描述、标签）
- `ItineraryMapView`：行程地图视图（高德地图 + Marker + Polyline 路线，按天切换图层）
- `BookingOption`：预订选项卡

**增量更新**：行程编辑时使用 `updateComponents` 消息，仅更新变更的节点。

---

## 6. 上下文管理策略（三层）

### 6.1 会话记忆（对话历史压缩）

```
每轮对话后：
  原始消息 → 始终写入 agent_memories（type='raw'，永久保留）
                    ↓
            token 数 > 阈值（4000）？
                    ├── 否：仅存 raw
                    └── 是：额外生成摘要
                              → 写入 agent_memories（type='summary'）
                              → 记录覆盖的 raw id 范围（covers_from/covers_to）

恢复上下文时：
  取最新 summary + summary 之后的所有 raw → 注入 Agent context
查看完整历史时：
  读取所有 type='raw' 记录
```

### 6.2 信息收集层（Manus 文件系统理念）

信息收集子图执行期间，搜索结果**不直接放入 LLM context**，而是写入 scratchpad 文件：

```
/sessions/{session_id}/
  content_agent.md      # 攻略/游记摘要
  location_agent.md     # POI 数据摘要
```

scratchpad 文件结构：
```markdown
## 已收集
- 大理古城：...摘要...
- 推荐酒店：...摘要...

## 待收集
- [ ] 餐饮推荐
- [ ] 当地交通
```

行程 Agent 只读取 scratchpad 摘要部分，而非原始搜索全文，大幅压缩 context。

原始搜索结果同步写入 `agent_memories`（type='raw'）永久保留。

**存储**：scratchpad 文件存服务器本地/对象存储（临时，会话结束可清理）；结构化摘要同步写入 `agent_memories`（type='scratchpad_summary'）。

### 6.3 全局状态（LangGraph Checkpoint）

LangGraph `checkpointer` 负责节点状态持久化，快照存入 `sessions.agent_state`（JSON），支持断点续跑。

---

## 7. 数据库表结构

```sql
-- 用户表
CREATE TABLE users (
  id            BIGINT PRIMARY KEY AUTO_INCREMENT,
  username      VARCHAR(64) UNIQUE NOT NULL,
  email         VARCHAR(128) UNIQUE NOT NULL,
  password_hash VARCHAR(256) NOT NULL,
  preferences   JSON,
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 用户跨会话记忆表
CREATE TABLE user_memories (
  id              BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id         BIGINT NOT NULL,
  category        VARCHAR(64),           -- preference/habit/restriction/interest
  content         TEXT NOT NULL,         -- 如"偏好靠窗座位"
  confidence      FLOAT DEFAULT 1.0,     -- 多次出现置信度更高
  source_session  VARCHAR(64),
  created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at      TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 旅行计划表
CREATE TABLE trips (
  id            BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id       BIGINT NOT NULL,
  title         VARCHAR(128),
  origin        VARCHAR(64),
  destination   VARCHAR(64),
  depart_date   DATE,
  return_date   DATE,
  people_count  INT,
  budget        DECIMAL(10,2),
  status        ENUM('planning','confirmed','completed') DEFAULT 'planning',
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 会话表
CREATE TABLE sessions (
  id            VARCHAR(64) PRIMARY KEY,   -- LangGraph thread_id
  user_id       BIGINT NOT NULL,
  trip_id       BIGINT,
  agent_state   JSON,                      -- LangGraph checkpoint 快照
  current_node  VARCHAR(64),
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at    TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (trip_id) REFERENCES trips(id)
);

-- Agent 记忆表
CREATE TABLE agent_memories (
  id            BIGINT PRIMARY KEY AUTO_INCREMENT,
  session_id    VARCHAR(64) NOT NULL,
  agent_type    VARCHAR(32) NOT NULL,      -- clarification/content/itinerary/...
  type          ENUM('raw', 'summary', 'scratchpad_summary'),
  content       TEXT NOT NULL,
  token_count   INT,
  covers_from   BIGINT NULL,               -- summary 覆盖起始 raw id
  covers_to     BIGINT NULL,               -- summary 覆盖结束 raw id
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_session_agent (session_id, agent_type),
  FOREIGN KEY (session_id) REFERENCES sessions(id)
);

-- 行程表
CREATE TABLE itineraries (
  id            BIGINT PRIMARY KEY AUTO_INCREMENT,
  trip_id       BIGINT NOT NULL,
  day_index     INT NOT NULL,
  date          DATE,
  content       JSON,                      -- 当天结构化行程数据
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (trip_id) REFERENCES trips(id)
);

-- 预订项表
CREATE TABLE bookings (
  id            BIGINT PRIMARY KEY AUTO_INCREMENT,
  trip_id       BIGINT NOT NULL,
  type          ENUM('flight','train','hotel','attraction'),
  provider      VARCHAR(64),              -- 携程/飞猪/12306 等
  external_id   VARCHAR(128),            -- 第三方订单号
  detail        JSON,                    -- 航班号/车次/房型等原始数据
  status        ENUM('suggested','confirmed','cancelled') DEFAULT 'suggested',
  price         DECIMAL(10,2),
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (trip_id) REFERENCES trips(id)
);

-- 日志表
CREATE TABLE logs (
  id            BIGINT PRIMARY KEY AUTO_INCREMENT,
  session_id    VARCHAR(64),
  agent_type    VARCHAR(32),
  level         ENUM('info','warning','error'),
  event         VARCHAR(128),
  payload       JSON,
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_session (session_id),
  INDEX idx_created (created_at)
);
```

---

## 8. 配置管理

所有第三方 API Key 及敏感配置统一通过环境变量注入，项目提供 `.env.example` 作为模板，`.env` 列入 `.gitignore`，**绝不提交真实密钥**，保证开源安全。

### 8.1 配置文件结构

```
backend/
  .env.example     # 模板，提交到 git，所有 key 填占位符
  .env             # 真实值，gitignore
  config/
    settings.py    # 统一读取入口，使用 pydantic-settings
```

### 8.2 `.env.example`

```dotenv
# ── LLM ──────────────────────────────────────────
ANTHROPIC_API_KEY=your_anthropic_api_key_here
# OPENAI_API_KEY=your_openai_api_key_here  # 备用

# ── LangSmith（可选，不填则跳过 tracing）─────────
LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_PROJECT=awesome-trip

# ── 地图 ─────────────────────────────────────────
AMAP_API_KEY=your_amap_api_key_here          # 高德地图后端 API
AMAP_JS_KEY=your_amap_js_key_here            # 高德地图前端 JS SDK

# ── 内容搜索 ─────────────────────────────────────
SERPER_API_KEY=your_serper_api_key_here      # Google 搜索

# ── 旅游内容平台（可选，不填则降级为搜索）────────
MAFENGWO_API_KEY=your_mafengwo_api_key_here  # 马蜂窝
QIONGYOU_API_KEY=your_qiongyou_api_key_here  # 穷游
DIANPING_API_KEY=your_dianping_api_key_here  # 大众点评

# ── 交通 ─────────────────────────────────────────
FLIGHTMASTER_API_KEY=your_flightmaster_api_key_here  # 航班管家
VARIFLIGHT_API_KEY=your_variflight_api_key_here      # 飞常准

# ── 酒店/预订 ─────────────────────────────────────
CTRIP_APP_KEY=your_ctrip_app_key_here        # 携程
CTRIP_APP_SECRET=your_ctrip_app_secret_here
FLIGGY_APP_KEY=your_fliggy_app_key_here      # 飞猪
FLIGGY_APP_SECRET=your_fliggy_app_secret_here

# ── 数据库 ────────────────────────────────────────
DB_HOST=localhost
DB_PORT=3306
DB_NAME=awesome_trip
DB_USER=your_db_user
DB_PASSWORD=your_db_password

# ── 应用 ─────────────────────────────────────────
SECRET_KEY=your_jwt_secret_key_here
DEBUG=false
```

### 8.3 `config/settings.py`（统一读取入口）

```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # LLM
    anthropic_api_key: str
    # LangSmith
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "awesome-trip"
    # 地图
    amap_api_key: str
    amap_js_key: str
    # 搜索
    serper_api_key: str
    # 旅游内容（可选）
    mafengwo_api_key: str = ""
    qiongyou_api_key: str = ""
    dianping_api_key: str = ""
    # 交通
    flightmaster_api_key: str = ""
    variflight_api_key: str = ""
    # 酒店
    ctrip_app_key: str = ""
    ctrip_app_secret: str = ""
    fliggy_app_key: str = ""
    fliggy_app_secret: str = ""
    # 数据库
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "awesome_trip"
    db_user: str
    db_password: str
    # 应用
    secret_key: str
    debug: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

### 8.4 可选 Key 降级策略

非必填 key 为空时，对应 Agent 自动降级，不抛异常：

| Key 为空 | 降级行为 |
|---|---|
| `MAFENGWO_API_KEY` | 跳过马蜂窝，仅用 Google 搜索 |
| `QIONGYOU_API_KEY` | 跳过穷游 |
| `FLIGHTMASTER_API_KEY` | 航班 Agent 仅展示搜索链接 |
| `CTRIP_APP_KEY` | 酒店 Agent 仅展示搜索链接 |
| `LANGCHAIN_API_KEY` | 关闭 LangSmith tracing |

### 8.5 前端配置

前端 API Key（高德 JS SDK）通过 Vite 环境变量注入，同样不提交真实值：

```
frontend/
  .env.example     # VITE_AMAP_JS_KEY=your_amap_js_key_here
  .env             # gitignore
```

---

## 9. 日志系统

**双轨方案**：

| 轨道 | 工具 | 用途 |
|---|---|---|
| Agent 调试日志 | LangSmith | 每个节点的输入/输出/token 用量/耗时，可视化 trace，LangGraph 原生支持零代码接入 |
| 业务结构化日志 | Python logging + MySQL | 用户行为/API 调用结果/错误告警，JSON 格式持久化 |

---

## 9. 数据源可行性汇总

| 模块 | 数据源 | 早期方案 | 中期方案 |
|---|---|---|---|
| 地图/地点 | 高德开放平台 | 直接接入，免费额度充足 | — |
| 内容推荐 | Google Search（Serper）+ 马蜂窝 + 穷游 + 大众点评 | 搜索打底 + 链接跳转 | 申请马蜂窝/穷游合作 API |
| 酒店 | 携程开放平台 / 飞猪开放平台 | 搜索模拟推荐 + 跳转 | 申请直连 API（需企业资质） |
| 火车/高铁 | 12306-MCP | 直接接入，查询+跳转购票 | — |
| 航班 | 航班管家 / 飞常准 | Google 搜索聚合 + 跳转购票 | 申请携程机票分销合作 |

---

## 10. Agent 一览

| Agent | 是否在主流程 | 触发方式 | 关键依赖 |
|---|---|---|---|
| 需求澄清 Agent | ✅ | 同步 | A2UI v0.9 |
| 主编排 Agent（Supervisor） | ✅ | 同步 | LangGraph StateGraph |
| 内容 Agent | ✅ | 并行子图 | Serper / 马蜂窝 / 穷游 |
| 地点 Agent | ✅ | 并行子图 | 高德 POI API |
| 行程规划 Agent | ✅ | 同步 | scratchpad 摘要 |
| 航班 Agent | ✅ | 并行子图 | 航班管家 API |
| 火车 Agent | ✅ | 并行子图 | 12306-MCP |
| 酒店 Agent | ✅ | 并行子图 | 携程 / 飞猪 API |
| 行程编辑 Agent | ✅ | 按需触发 | A2UI updateComponents |
| 用户记忆总结 Agent | ❌ | 异步后台 | FastAPI BackgroundTasks |
