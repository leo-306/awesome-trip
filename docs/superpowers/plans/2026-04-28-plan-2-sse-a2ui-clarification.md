# Plan 2: SSE 通信层 + A2UI 渲染器 + 需求澄清 Agent

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现 SSE 实时推送通道、前端 A2UI 渲染器组件 catalog、需求澄清 Agent（通过 A2UI 表单收集旅行需求），用户填写表单后后端可收到结构化需求数据。

**Architecture:** FastAPI SSE endpoint 推送 A2UI JSON 事件流，前端订阅并驱动组件渲染；需求澄清 Agent 是 LangGraph 单节点图，通过 Anthropic Claude 生成 A2UI 表单描述，状态持久化到 sessions 表。

**Tech Stack:** FastAPI SSE (sse-starlette), LangGraph 0.2.x, langchain-anthropic, A2UI v0.9 JSON schema, React 19, TypeScript

**前置条件:** Plan 1 全部完成（后端可启动，数据库已初始化，认证接口通过）

---

## 文件结构

```
backend/
  requirements.txt                    # 新增 sse-starlette, langgraph, langchain-anthropic
  api/routes/
    chat.py                           # POST /api/chat/{session_id}, GET /api/stream/{session_id}
  agents/
    __init__.py
    clarification/
      __init__.py
      graph.py                        # LangGraph 需求澄清 Agent 图定义
      nodes.py                        # generate_form 节点：调用 Claude 生成 A2UI JSON
      state.py                        # ClarificationState TypedDict
      prompts.py                      # system prompt 模板
  schemas/
    chat.py                           # ChatRequest, SSEEvent schema
  services/
    session.py                        # 创建/读取 session，注入 user_memories
  tests/
    test_sse.py                       # SSE endpoint 测试
    test_clarification_agent.py       # 需求澄清 Agent 单元测试

frontend/src/
  components/
    a2ui/
      A2UIRenderer.tsx                # A2UI JSON → React 组件路由
      catalog/
        DateRangePicker.tsx
        LocationInput.tsx
        NumberStepper.tsx
        BudgetSlider.tsx
        MultiSelect.tsx
  hooks/
    useSSE.ts                         # SSE 订阅 hook
  store/
    chatStore.ts                      # 会话状态、A2UI 组件列表
  pages/
    PlanningPage.tsx                  # 规划主页面（表单 + 聊天）
```

---

### Task 1: 后端依赖更新

**Files:**
- Modify: `backend/requirements.txt`

- [ ] **Step 1: 追加新依赖**

在 `requirements.txt` 末尾追加：

```
sse-starlette==2.1.3
langgraph==0.2.55
langchain-anthropic==0.3.3
langchain-core==0.3.28
tiktoken==0.8.0
```

- [ ] **Step 2: 安装**

```bash
cd backend && pip install -r requirements.txt
```

期望：安装无报错

- [ ] **Step 3: 提交**

```bash
git add backend/requirements.txt
git commit -m "chore: add langgraph and sse dependencies"
```

---

### Task 2: Session 服务

**Files:**
- Create: `backend/services/session.py`
- Create: `backend/schemas/chat.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_session_service.py`：

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User
from db.models.trip import TripSession
from services.session import create_session, get_session


@pytest.fixture(scope="module")
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    user = User(username="u1", email="u1@test.com", password_hash="h")
    s.add(user)
    s.commit()
    yield s, user.id
    s.close()


def test_create_and_get_session(db_session):
    db, user_id = db_session
    sess = create_session(db, user_id=user_id)
    assert sess.id is not None
    fetched = get_session(db, sess.id)
    assert fetched.user_id == user_id


def test_session_id_is_uuid(db_session):
    db, user_id = db_session
    sess = create_session(db, user_id=user_id)
    import uuid
    uuid.UUID(sess.id)  # 不抛异常即通过
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_session_service.py -v
```

期望：`ImportError`

- [ ] **Step 3: 实现 services/session.py**

```python
import uuid
from sqlalchemy.orm import Session as DBSession
from db.models.trip import TripSession
from db.models.user import UserMemory


def create_session(db: DBSession, user_id: int, trip_id: int | None = None) -> TripSession:
    session = TripSession(
        id=str(uuid.uuid4()),
        user_id=user_id,
        trip_id=trip_id,
        current_node="clarification",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: DBSession, session_id: str) -> TripSession | None:
    return db.query(TripSession).filter(TripSession.id == session_id).first()


def get_user_memories(db: DBSession, user_id: int) -> list[str]:
    """读取用户跨会话记忆，注入 Agent system prompt"""
    memories = (
        db.query(UserMemory)
        .filter(UserMemory.user_id == user_id)
        .order_by(UserMemory.updated_at.desc())
        .limit(20)
        .all()
    )
    return [f"[{m.category}] {m.content}" for m in memories]
```

- [ ] **Step 4: 创建 schemas/chat.py**

```python
from pydantic import BaseModel
from typing import Any


class ChatRequest(BaseModel):
    message: str


class SSEEvent(BaseModel):
    event: str   # a2ui_update | agent_status | itinerary | error
    data: Any
```

- [ ] **Step 5: 运行测试，确认通过**

```bash
pytest tests/test_session_service.py -v
```

期望：3 passed

- [ ] **Step 6: 提交**

```bash
git add backend/services/session.py backend/schemas/chat.py backend/tests/test_session_service.py
git commit -m "feat: add session service and chat schemas"
```

---

### Task 3: 需求澄清 Agent

**Files:**
- Create: `backend/agents/clarification/state.py`
- Create: `backend/agents/clarification/prompts.py`
- Create: `backend/agents/clarification/nodes.py`
- Create: `backend/agents/clarification/graph.py`

- [ ] **Step 1: 创建 state.py**

```python
from typing import TypedDict, Any


class ClarificationState(TypedDict):
    session_id: str
    user_id: int
    user_message: str          # 用户本次输入
    user_memories: list[str]   # 跨会话记忆
    requirements: dict         # 已收集的需求字段
    a2ui_response: dict | None # 生成的 A2UI JSON
    is_complete: bool          # 需求是否收集完整
    messages: list[dict]       # 对话历史
```

- [ ] **Step 2: 创建 prompts.py**

```python
SYSTEM_PROMPT = """你是一个旅行规划助手，负责通过交互表单收集用户的旅行需求。

用户记忆（跨会话偏好）：
{user_memories}

你的任务：
1. 分析用户输入，判断已知/缺失的旅行信息
2. 生成符合 A2UI v0.9 规范的 JSON，渲染交互表单收集缺失信息
3. 当以下字段全部已知时，将 is_complete 设为 true：
   - origin（出发地）
   - destination（目的地）
   - depart_date（出发日期）
   - return_date（返回日期）
   - people_count（出行人数）
   - budget（预算范围，可选）
   - preferences（出行偏好，可选）

A2UI 组件 catalog（只能使用以下组件）：
- LocationInput：地点输入，props: {{label, placeholder, field}}
- DateRangePicker：日期范围，props: {{label, startField, endField}}
- NumberStepper：数字步进，props: {{label, field, min, max}}
- BudgetSlider：预算滑块，props: {{label, field, min, max, step}}
- MultiSelect：多选，props: {{label, field, options: [{{value, label}}]}}

输出格式（JSON）：
{{
  "a2ui": {{
    "version": "0.9",
    "components": [
      {{"id": "c1", "type": "LocationInput", "props": {{"label": "出发城市", "field": "origin"}}}}
    ]
  }},
  "requirements": {{已收集的字段键值对}},
  "is_complete": false,
  "message": "简短说明（如：请告诉我您的出行日期）"
}}
"""
```

- [ ] **Step 3: 创建 nodes.py**

```python
import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from agents.clarification.state import ClarificationState
from agents.clarification.prompts import SYSTEM_PROMPT
from config.settings import get_settings

settings = get_settings()


def generate_form_node(state: ClarificationState) -> ClarificationState:
    """调用 Claude 分析需求，生成 A2UI 表单 JSON"""
    llm = ChatAnthropic(
        model="claude-opus-4-5",
        api_key=settings.anthropic_api_key,
        max_tokens=2048,
    )

    memories_str = "\n".join(state["user_memories"]) if state["user_memories"] else "暂无"
    system = SYSTEM_PROMPT.format(user_memories=memories_str)

    messages = state["messages"] + [
        {"role": "user", "content": state["user_message"]}
    ]

    lc_messages = [SystemMessage(content=system)] + [
        HumanMessage(content=m["content"]) if m["role"] == "user"
        else type("AI", (), {"content": m["content"]})()
        for m in messages
    ]

    response = llm.invoke(lc_messages)
    raw = response.content

    # 解析 JSON 输出
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        import re
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        parsed = json.loads(match.group()) if match else {}

    updated_messages = messages + [{"role": "assistant", "content": raw}]

    return {
        **state,
        "a2ui_response": parsed.get("a2ui"),
        "requirements": {**state.get("requirements", {}), **parsed.get("requirements", {})},
        "is_complete": parsed.get("is_complete", False),
        "messages": updated_messages,
    }
```

- [ ] **Step 4: 创建 graph.py**

```python
from langgraph.graph import StateGraph, END
from agents.clarification.state import ClarificationState
from agents.clarification.nodes import generate_form_node


def build_clarification_graph():
    graph = StateGraph(ClarificationState)
    graph.add_node("generate_form", generate_form_node)
    graph.set_entry_point("generate_form")
    graph.add_edge("generate_form", END)
    return graph.compile()


clarification_graph = build_clarification_graph()
```

- [ ] **Step 5: 写单元测试**

新建 `backend/tests/test_clarification_agent.py`：

```python
import pytest
from unittest.mock import patch, MagicMock
from agents.clarification.nodes import generate_form_node
from agents.clarification.state import ClarificationState


def make_state(message: str) -> ClarificationState:
    return ClarificationState(
        session_id="sess-001",
        user_id=1,
        user_message=message,
        user_memories=[],
        requirements={},
        a2ui_response=None,
        is_complete=False,
        messages=[],
    )


@patch("agents.clarification.nodes.ChatAnthropic")
def test_generate_form_returns_a2ui(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='''{
        "a2ui": {
            "version": "0.9",
            "components": [
                {"id": "c1", "type": "LocationInput", "props": {"label": "出发城市", "field": "origin"}}
            ]
        },
        "requirements": {},
        "is_complete": false,
        "message": "请告诉我出发城市"
    }''')

    state = make_state("我想去大理玩")
    result = generate_form_node(state)

    assert result["a2ui_response"] is not None
    assert result["a2ui_response"]["version"] == "0.9"
    assert len(result["a2ui_response"]["components"]) == 1
    assert result["is_complete"] is False


@patch("agents.clarification.nodes.ChatAnthropic")
def test_generate_form_marks_complete(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='''{
        "a2ui": {"version": "0.9", "components": []},
        "requirements": {
            "origin": "北京", "destination": "大理",
            "depart_date": "2026-05-01", "return_date": "2026-05-07",
            "people_count": 2
        },
        "is_complete": true,
        "message": "需求已收集完毕"
    }''')

    state = make_state("北京出发，大理，5月1日到7日，2人")
    result = generate_form_node(state)

    assert result["is_complete"] is True
    assert result["requirements"]["origin"] == "北京"
    assert result["requirements"]["destination"] == "大理"


@patch("agents.clarification.nodes.ChatAnthropic")
def test_messages_accumulate(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='{"a2ui":{"version":"0.9","components":[]},"requirements":{},"is_complete":false,"message":"ok"}')

    state = make_state("你好")
    result = generate_form_node(state)
    assert len(result["messages"]) == 2  # user + assistant
```

- [ ] **Step 6: 运行测试**

```bash
pytest tests/test_clarification_agent.py -v
```

期望：3 passed

- [ ] **Step 7: 提交**

```bash
git add backend/agents/ backend/tests/test_clarification_agent.py
git commit -m "feat: add clarification agent with A2UI form generation"
```

---

### Task 4: SSE + Chat 路由

**Files:**
- Create: `backend/api/routes/chat.py`
- Modify: `backend/api/main.py`

- [ ] **Step 1: 写 SSE 测试**

新建 `backend/tests/test_sse.py`：

```python
import pytest
from fastapi.testclient import TestClient
from api.main import app
from tests.conftest import *  # noqa


def get_token(client):
    client.post("/api/auth/register", json={
        "username": "sse_user", "email": "sse@test.com", "password": "pass1234"
    })
    resp = client.post("/api/auth/login", json={"email": "sse@test.com", "password": "pass1234"})
    return resp.json()["access_token"]


def test_create_session(client):
    token = get_token(client)
    resp = client.post(
        "/api/chat/session",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    assert "session_id" in resp.json()


def test_stream_endpoint_exists(client):
    token = get_token(client)
    session_resp = client.post(
        "/api/chat/session",
        headers={"Authorization": f"Bearer {token}"},
    )
    session_id = session_resp.json()["session_id"]
    # SSE 连接建立即返回 200，TestClient 不实际消费流
    with client.stream("GET", f"/api/stream/{session_id}",
                        headers={"Authorization": f"Bearer {token}"}) as r:
        assert r.status_code == 200
        assert "text/event-stream" in r.headers["content-type"]
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_sse.py -v
```

期望：`404 Not Found`

- [ ] **Step 3: 创建 api/routes/chat.py**

```python
import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from db.models.user import User
from db.models.trip import TripSession
from schemas.chat import ChatRequest
from services.session import create_session, get_session, get_user_memories
from agents.clarification.graph import clarification_graph
from agents.clarification.state import ClarificationState

router = APIRouter(tags=["chat"])

# 内存队列：session_id -> asyncio.Queue
_sse_queues: dict[str, asyncio.Queue] = {}


def get_or_create_queue(session_id: str) -> asyncio.Queue:
    if session_id not in _sse_queues:
        _sse_queues[session_id] = asyncio.Queue()
    return _sse_queues[session_id]


@router.post("/chat/session", status_code=201)
def create_chat_session(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = create_session(db, user_id=current_user.id)
    return {"session_id": session.id}


@router.get("/stream/{session_id}")
async def stream(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = get_session(db, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    queue = get_or_create_queue(session_id)

    async def event_generator():
        yield "data: {\"event\": \"connected\"}\n\n"
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30.0)
                yield f"data: {json.dumps(event)}\n\n"
                if event.get("event") == "done":
                    break
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat/{session_id}")
async def chat(
    session_id: str,
    req: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = get_session(db, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    queue = get_or_create_queue(session_id)
    memories = get_user_memories(db, current_user.id)

    state = ClarificationState(
        session_id=session_id,
        user_id=current_user.id,
        user_message=req.message,
        user_memories=memories,
        requirements=session.agent_state.get("requirements", {}) if session.agent_state else {},
        a2ui_response=None,
        is_complete=False,
        messages=session.agent_state.get("messages", []) if session.agent_state else [],
    )

    result = clarification_graph.invoke(state)

    # 更新 session 状态
    session.agent_state = {
        "requirements": result["requirements"],
        "messages": result["messages"],
        "is_complete": result["is_complete"],
    }
    db.commit()

    # 推送 A2UI 事件到 SSE 队列
    await queue.put({
        "event": "a2ui_update",
        "data": result["a2ui_response"],
    })

    if result["is_complete"]:
        await queue.put({"event": "agent_status", "data": {"node": "clarification_done"}})

    return {"status": "ok", "is_complete": result["is_complete"]}
```

- [ ] **Step 4: 注册路由到 main.py**

在 `backend/api/main.py` 中追加：

```python
from api.routes import auth, chat   # 修改原有 import

app.include_router(auth.router, prefix="/api")
app.include_router(chat.router, prefix="/api")  # 新增
```

- [ ] **Step 5: 运行 SSE 测试**

```bash
pytest tests/test_sse.py -v
```

期望：2 passed

- [ ] **Step 6: 提交**

```bash
git add backend/api/routes/chat.py backend/api/main.py backend/tests/test_sse.py
git commit -m "feat: add SSE streaming endpoint and chat route"
```

---

### Task 5: 前端 A2UI 渲染器

**Files:**
- Create: `frontend/src/hooks/useSSE.ts`
- Create: `frontend/src/store/chatStore.ts`
- Create: `frontend/src/components/a2ui/catalog/LocationInput.tsx`
- Create: `frontend/src/components/a2ui/catalog/DateRangePicker.tsx`
- Create: `frontend/src/components/a2ui/catalog/NumberStepper.tsx`
- Create: `frontend/src/components/a2ui/catalog/BudgetSlider.tsx`
- Create: `frontend/src/components/a2ui/catalog/MultiSelect.tsx`
- Create: `frontend/src/components/a2ui/A2UIRenderer.tsx`

- [ ] **Step 1: 安装前端依赖**

```bash
cd frontend
npm install @types/eventsource
```

- [ ] **Step 2: 创建 useSSE.ts**

```typescript
import { useEffect, useRef } from "react";
import { useChatStore } from "../store/chatStore";

export function useSSE(sessionId: string | null) {
  const esRef = useRef<EventSource | null>(null);
  const { handleSSEEvent } = useChatStore();

  useEffect(() => {
    if (!sessionId) return;
    const token = localStorage.getItem("access_token");
    const url = `${import.meta.env.VITE_API_BASE_URL}/api/stream/${sessionId}?token=${token}`;
    const es = new EventSource(url);
    esRef.current = es;

    es.onmessage = (e) => {
      try {
        const payload = JSON.parse(e.data);
        handleSSEEvent(payload);
      } catch {
        // ignore parse error
      }
    };

    es.onerror = () => {
      es.close();
    };

    return () => {
      es.close();
    };
  }, [sessionId]);
}
```

- [ ] **Step 3: 创建 chatStore.ts**

```typescript
import { create } from "zustand";
import client from "../api/client";

interface A2UIComponent {
  id: string;
  type: string;
  props: Record<string, unknown>;
}

interface A2UIResponse {
  version: string;
  components: A2UIComponent[];
}

interface ChatState {
  sessionId: string | null;
  a2uiComponents: A2UIComponent[];
  isComplete: boolean;
  agentStatus: string;
  formValues: Record<string, unknown>;
  createSession: () => Promise<void>;
  sendMessage: (message: string) => Promise<void>;
  handleSSEEvent: (event: { event: string; data: unknown }) => void;
  setFormValue: (field: string, value: unknown) => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  sessionId: null,
  a2uiComponents: [],
  isComplete: false,
  agentStatus: "idle",
  formValues: {},

  createSession: async () => {
    const { data } = await client.post("/api/chat/session");
    set({ sessionId: data.session_id });
  },

  sendMessage: async (message: string) => {
    const { sessionId, formValues } = get();
    if (!sessionId) return;
    set({ agentStatus: "thinking" });
    await client.post(`/api/chat/${sessionId}`, {
      message: message || JSON.stringify(formValues),
    });
  },

  handleSSEEvent: (event) => {
    if (event.event === "a2ui_update" && event.data) {
      const a2ui = event.data as A2UIResponse;
      set({ a2uiComponents: a2ui.components ?? [], agentStatus: "waiting_input" });
    }
    if (event.event === "agent_status") {
      const status = (event.data as { node: string }).node;
      set({ agentStatus: status });
      if (status === "clarification_done") {
        set({ isComplete: true });
      }
    }
    if (event.event === "error") {
      set({ agentStatus: "error" });
    }
  },

  setFormValue: (field, value) => {
    set((s) => ({ formValues: { ...s.formValues, [field]: value } }));
  },
}));
```

- [ ] **Step 4: 创建 catalog 组件**

`frontend/src/components/a2ui/catalog/LocationInput.tsx`:

```typescript
import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  placeholder?: string;
  field: string;
}

export function LocationInput({ label, placeholder, field }: Props) {
  const { formValues, setFormValue } = useChatStore();
  return (
    <div className="form-field">
      <label>{label}</label>
      <input
        type="text"
        placeholder={placeholder ?? `请输入${label}`}
        value={(formValues[field] as string) ?? ""}
        onChange={(e) => setFormValue(field, e.target.value)}
      />
    </div>
  );
}
```

`frontend/src/components/a2ui/catalog/DateRangePicker.tsx`:

```typescript
import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  startField: string;
  endField: string;
}

export function DateRangePicker({ label, startField, endField }: Props) {
  const { formValues, setFormValue } = useChatStore();
  return (
    <div className="form-field">
      <label>{label}</label>
      <div style={{ display: "flex", gap: 8 }}>
        <input
          type="date"
          value={(formValues[startField] as string) ?? ""}
          onChange={(e) => setFormValue(startField, e.target.value)}
        />
        <span>→</span>
        <input
          type="date"
          value={(formValues[endField] as string) ?? ""}
          onChange={(e) => setFormValue(endField, e.target.value)}
        />
      </div>
    </div>
  );
}
```

`frontend/src/components/a2ui/catalog/NumberStepper.tsx`:

```typescript
import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  field: string;
  min?: number;
  max?: number;
}

export function NumberStepper({ label, field, min = 1, max = 20 }: Props) {
  const { formValues, setFormValue } = useChatStore();
  const value = (formValues[field] as number) ?? min;
  return (
    <div className="form-field">
      <label>{label}</label>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <button onClick={() => setFormValue(field, Math.max(min, value - 1))}>−</button>
        <span>{value}</span>
        <button onClick={() => setFormValue(field, Math.min(max, value + 1))}>+</button>
      </div>
    </div>
  );
}
```

`frontend/src/components/a2ui/catalog/BudgetSlider.tsx`:

```typescript
import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  field: string;
  min?: number;
  max?: number;
  step?: number;
}

export function BudgetSlider({ label, field, min = 1000, max = 50000, step = 500 }: Props) {
  const { formValues, setFormValue } = useChatStore();
  const value = (formValues[field] as number) ?? min;
  return (
    <div className="form-field">
      <label>{label}：¥{value.toLocaleString()}</label>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => setFormValue(field, Number(e.target.value))}
        style={{ width: "100%" }}
      />
    </div>
  );
}
```

`frontend/src/components/a2ui/catalog/MultiSelect.tsx`:

```typescript
import { useChatStore } from "../../../store/chatStore";

interface Option {
  value: string;
  label: string;
}

interface Props {
  label: string;
  field: string;
  options: Option[];
}

export function MultiSelect({ label, field, options }: Props) {
  const { formValues, setFormValue } = useChatStore();
  const selected = (formValues[field] as string[]) ?? [];

  const toggle = (val: string) => {
    setFormValue(
      field,
      selected.includes(val) ? selected.filter((v) => v !== val) : [...selected, val]
    );
  };

  return (
    <div className="form-field">
      <label>{label}</label>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        {options.map((opt) => (
          <button
            key={opt.value}
            onClick={() => toggle(opt.value)}
            style={{
              padding: "4px 12px",
              borderRadius: 16,
              background: selected.includes(opt.value) ? "#1677ff" : "#f0f0f0",
              color: selected.includes(opt.value) ? "#fff" : "#333",
              border: "none",
              cursor: "pointer",
            }}
          >
            {opt.label}
          </button>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 5: 创建 A2UIRenderer.tsx**

```typescript
import { LocationInput } from "./catalog/LocationInput";
import { DateRangePicker } from "./catalog/DateRangePicker";
import { NumberStepper } from "./catalog/NumberStepper";
import { BudgetSlider } from "./catalog/BudgetSlider";
import { MultiSelect } from "./catalog/MultiSelect";

const CATALOG: Record<string, React.ComponentType<Record<string, unknown>>> = {
  LocationInput: LocationInput as React.ComponentType<Record<string, unknown>>,
  DateRangePicker: DateRangePicker as React.ComponentType<Record<string, unknown>>,
  NumberStepper: NumberStepper as React.ComponentType<Record<string, unknown>>,
  BudgetSlider: BudgetSlider as React.ComponentType<Record<string, unknown>>,
  MultiSelect: MultiSelect as React.ComponentType<Record<string, unknown>>,
};

interface A2UIComponent {
  id: string;
  type: string;
  props: Record<string, unknown>;
}

interface Props {
  components: A2UIComponent[];
  onSubmit: () => void;
}

export function A2UIRenderer({ components, onSubmit }: Props) {
  return (
    <div className="a2ui-form">
      {components.map((comp) => {
        const Component = CATALOG[comp.type];
        if (!Component) {
          console.warn(`A2UI: unknown component type "${comp.type}"`);
          return null;
        }
        return <Component key={comp.id} {...comp.props} />;
      })}
      {components.length > 0 && (
        <button
          onClick={onSubmit}
          style={{
            marginTop: 16,
            padding: "8px 24px",
            background: "#1677ff",
            color: "#fff",
            border: "none",
            borderRadius: 6,
            cursor: "pointer",
            fontSize: 15,
          }}
        >
          下一步
        </button>
      )}
    </div>
  );
}
```

- [ ] **Step 6: 创建 PlanningPage.tsx**

```typescript
import { useEffect } from "react";
import { useChatStore } from "../store/chatStore";
import { useSSE } from "../hooks/useSSE";
import { A2UIRenderer } from "../components/a2ui/A2UIRenderer";

export function PlanningPage() {
  const { sessionId, a2uiComponents, agentStatus, isComplete, createSession, sendMessage } =
    useChatStore();

  useSSE(sessionId);

  useEffect(() => {
    createSession().then(() => {
      sendMessage("开始规划我的旅行");
    });
  }, []);

  const handleSubmit = () => {
    sendMessage("");
  };

  return (
    <div style={{ maxWidth: 600, margin: "40px auto", padding: 24 }}>
      <h1>旅行规划</h1>
      {agentStatus === "thinking" && <p>AI 正在思考...</p>}
      {isComplete ? (
        <p>✅ 需求收集完毕，正在规划行程...</p>
      ) : (
        <A2UIRenderer components={a2uiComponents} onSubmit={handleSubmit} />
      )}
    </div>
  );
}
```

- [ ] **Step 7: 更新 App.tsx 引入页面**

```typescript
import { PlanningPage } from "./pages/PlanningPage";

function App() {
  return <PlanningPage />;
}

export default App;
```

- [ ] **Step 8: 启动前端验证**

```bash
cd frontend && npm run dev
```

打开 http://localhost:5173，期望：页面加载后 1-2 秒内出现 A2UI 表单组件（需要后端运行中），无控制台报错

- [ ] **Step 9: 提交**

```bash
git add frontend/src/
git commit -m "feat: add A2UI renderer, SSE hook, and clarification form UI"
```

---

### Task 6: 端到端联调

- [ ] **Step 1: 启动后端**

```bash
cd backend && uvicorn api.main:app --reload --port 8000
```

- [ ] **Step 2: 启动前端**

```bash
cd frontend && npm run dev
```

- [ ] **Step 3: 手动测试完整流程**

1. 打开 http://localhost:5173
2. 等待 A2UI 表单渲染（LocationInput + DateRangePicker + NumberStepper 等）
3. 填写表单数据
4. 点击"下一步"
5. 期望：页面显示"需求收集完毕"或再次出现补充表单

- [ ] **Step 4: 运行全量测试**

```bash
cd backend && pytest -v
```

期望：全部 passed，无 failed

- [ ] **Step 5: 提交**

```bash
git add -A && git commit -m "chore: plan 2 complete - SSE + A2UI + clarification agent all working"
```
