# Plan 4: 行程规划 Agent + 高德地图路线展示 + 行程编辑 Agent

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现行程规划 Agent（读取 scratchpad 摘要生成含 waypoints 坐标的每日行程 JSON）、前端高德地图路线展示（Marker + Polyline 按天切换）、行程编辑 Agent（A2UI 增量更新）。

**Architecture:** 行程 Agent 从 scratchpad 读取内容/地点摘要，生成结构化 JSON 持久化到 itineraries 表；前端 `ItineraryMapView` 组件集成高德 JS SDK，按天渲染路线图层；编辑 Agent 接收用户自然语言指令，通过 A2UI `updateComponents` 局部更新。

**Tech Stack:** LangGraph, langchain-anthropic, 高德地图 JS API 2.0, React 19, TypeScript

**前置条件:** Plan 3 全部完成（信息收集子图可运行，scratchpad 有数据写入）

---

## 文件结构

```
backend/
  agents/
    itinerary/
      __init__.py
      state.py              # ItineraryState
      nodes.py              # generate_itinerary 节点
      prompts.py            # 行程生成 system prompt
      graph.py              # 行程规划图
    editor/
      __init__.py
      state.py              # EditorState
      nodes.py              # edit_itinerary 节点
      graph.py              # 编辑图
  api/routes/
    itinerary.py            # GET /api/trips/{trip_id}/itinerary
  services/
    itinerary_store.py      # itineraries 表读写
  tests/
    test_itinerary_agent.py
    test_editor_agent.py
    test_itinerary_api.py

frontend/src/
  components/
    a2ui/catalog/
      ItineraryCard.tsx     # 行程卡片（图文）
      ItineraryMapView.tsx  # 高德地图路线展示
  pages/
    ItineraryPage.tsx       # 行程展示主页
  store/
    itineraryStore.ts       # 行程状态管理
```

---

### Task 1: 行程持久化服务

**Files:**
- Create: `backend/services/itinerary_store.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_itinerary_store.py`：

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User
from db.models.trip import Trip, Itinerary
from services.itinerary_store import ItineraryStore


@pytest.fixture(scope="module")
def db_with_trip():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    user = User(username="itin_user", email="itin@test.com", password_hash="h")
    db.add(user)
    db.commit()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    db.add(trip)
    db.commit()
    yield db, trip.id
    db.close()


def test_save_and_get_itinerary(db_with_trip):
    db, trip_id = db_with_trip
    store = ItineraryStore(db)
    day_content = {
        "day": 1,
        "date": "2026-05-01",
        "waypoints": [
            {"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "attraction"}
        ],
        "schedule": {"morning": "游览古城", "afternoon": "环洱海骑行", "evening": "洋人街晚餐"},
    }
    itin = store.save_day(trip_id=trip_id, day_index=1, date_str="2026-05-01", content=day_content)
    assert itin.id is not None
    assert itin.day_index == 1


def test_get_all_days(db_with_trip):
    db, trip_id = db_with_trip
    store = ItineraryStore(db)
    store.save_day(trip_id, 2, "2026-05-02", {"day": 2, "waypoints": [], "schedule": {}})
    days = store.get_all_days(trip_id)
    assert len(days) >= 2


def test_update_day(db_with_trip):
    db, trip_id = db_with_trip
    store = ItineraryStore(db)
    itin = store.save_day(trip_id, 3, "2026-05-03", {"day": 3, "waypoints": [], "schedule": {"morning": "原始内容"}})
    updated = store.update_day(itin.id, {"day": 3, "waypoints": [], "schedule": {"morning": "更新后内容"}})
    assert updated.content["schedule"]["morning"] == "更新后内容"
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_itinerary_store.py -v
```

- [ ] **Step 3: 实现 services/itinerary_store.py**

```python
from datetime import date
from sqlalchemy.orm import Session
from db.models.trip import Itinerary


class ItineraryStore:
    def __init__(self, db: Session):
        self.db = db

    def save_day(self, trip_id: int, day_index: int, date_str: str, content: dict) -> Itinerary:
        from datetime import date as date_type
        itin = Itinerary(
            trip_id=trip_id,
            day_index=day_index,
            date=date_type.fromisoformat(date_str) if date_str else None,
            content=content,
        )
        self.db.add(itin)
        self.db.commit()
        self.db.refresh(itin)
        return itin

    def get_all_days(self, trip_id: int) -> list[Itinerary]:
        return (
            self.db.query(Itinerary)
            .filter(Itinerary.trip_id == trip_id)
            .order_by(Itinerary.day_index)
            .all()
        )

    def update_day(self, itinerary_id: int, content: dict) -> Itinerary:
        itin = self.db.query(Itinerary).filter(Itinerary.id == itinerary_id).first()
        if not itin:
            raise ValueError(f"Itinerary {itinerary_id} not found")
        itin.content = content
        self.db.commit()
        self.db.refresh(itin)
        return itin
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_itinerary_store.py -v
```

期望：3 passed

- [ ] **Step 5: 提交**

```bash
git add backend/services/itinerary_store.py backend/tests/test_itinerary_store.py
git commit -m "feat: add itinerary persistence service"
```

---

### Task 2: 行程规划 Agent

**Files:**
- Create: `backend/agents/itinerary/state.py`
- Create: `backend/agents/itinerary/prompts.py`
- Create: `backend/agents/itinerary/nodes.py`
- Create: `backend/agents/itinerary/graph.py`

- [ ] **Step 1: 创建 state.py**

```python
from typing import TypedDict


class ItineraryState(TypedDict):
    session_id: str
    trip_id: int
    requirements: dict          # 来自需求澄清 Agent
    content_summary: str        # scratchpad content_agent 摘要
    location_summary: str       # scratchpad location_agent 摘要
    user_memories: list[str]    # 用户跨会话偏好
    itinerary_days: list[dict]  # 生成的每日行程 JSON
    is_complete: bool
```

- [ ] **Step 2: 创建 prompts.py**

```python
ITINERARY_PROMPT = """你是专业旅行规划师。根据以下信息生成详细的旅行行程。

用户需求：
{requirements}

用户偏好（跨会话记忆）：
{user_memories}

目的地内容摘要（来自攻略搜索）：
{content_summary}

目的地 POI 数据（来自高德地图）：
{location_summary}

请生成每日行程，严格按以下 JSON 格式输出，不要有其他内容：
[
  {{
    "day": 1,
    "date": "YYYY-MM-DD",
    "waypoints": [
      {{"name": "景点名称", "lng": 经度数字, "lat": 纬度数字, "type": "attraction|food|hotel|transport"}}
    ],
    "schedule": {{
      "morning": "上午活动描述（含交通方式）",
      "afternoon": "下午活动描述",
      "evening": "晚上活动描述"
    }},
    "meals": {{
      "breakfast": "早餐推荐（餐厅名或描述）",
      "lunch": "午餐推荐",
      "dinner": "晚餐推荐"
    }},
    "accommodation": "住宿推荐（酒店名或区域）",
    "tips": "当天小贴士"
  }}
]

注意：
- waypoints 坐标必须使用 location_summary 中的真实坐标
- 按照出发日期到返回日期生成对应天数的行程
- 结合用户偏好个性化推荐
"""
```

- [ ] **Step 3: 创建 nodes.py**

```python
import json
import re
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from agents.itinerary.state import ItineraryState
from agents.itinerary.prompts import ITINERARY_PROMPT
from agents.scratchpad.manager import scratchpad
from config.settings import get_settings

settings = get_settings()


def generate_itinerary_node(state: ItineraryState) -> dict:
    """读取 scratchpad 摘要，生成每日行程 JSON"""
    # 读取 scratchpad 摘要（只取已收集部分，不传原始搜索全文）
    content_summary = scratchpad.get_collected_summary(state["session_id"], "content_agent")
    location_summary = scratchpad.get_collected_summary(state["session_id"], "location_agent")

    req = state["requirements"]
    memories_str = "\n".join(state["user_memories"]) if state["user_memories"] else "暂无偏好记录"

    prompt = ITINERARY_PROMPT.format(
        requirements=json.dumps(req, ensure_ascii=False, indent=2),
        user_memories=memories_str,
        content_summary=content_summary or "暂无内容数据",
        location_summary=location_summary or "暂无 POI 数据",
    )

    llm = ChatAnthropic(
        model="claude-opus-4-5",
        api_key=settings.anthropic_api_key,
        max_tokens=8192,
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    raw = response.content

    # 提取 JSON 数组
    try:
        days = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        days = json.loads(match.group()) if match else []

    return {
        "itinerary_days": days,
        "content_summary": content_summary,
        "location_summary": location_summary,
        "is_complete": len(days) > 0,
    }
```

- [ ] **Step 4: 创建 graph.py**

```python
from langgraph.graph import StateGraph, END
from agents.itinerary.state import ItineraryState
from agents.itinerary.nodes import generate_itinerary_node


def build_itinerary_graph():
    graph = StateGraph(ItineraryState)
    graph.add_node("generate_itinerary", generate_itinerary_node)
    graph.set_entry_point("generate_itinerary")
    graph.add_edge("generate_itinerary", END)
    return graph.compile()


itinerary_graph = build_itinerary_graph()
```

- [ ] **Step 5: 写测试**

新建 `backend/tests/test_itinerary_agent.py`：

```python
import pytest
from unittest.mock import patch, MagicMock
from agents.itinerary.nodes import generate_itinerary_node
from agents.itinerary.state import ItineraryState

MOCK_ITINERARY = '''[
  {
    "day": 1,
    "date": "2026-05-01",
    "waypoints": [
      {"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "attraction"}
    ],
    "schedule": {"morning": "游览古城", "afternoon": "环洱海骑行", "evening": "洋人街晚餐"},
    "meals": {"breakfast": "客栈早餐", "lunch": "古城米线", "dinner": "洋人街烧烤"},
    "accommodation": "大理古城客栈",
    "tips": "古城内步行即可"
  }
]'''


def make_state() -> ItineraryState:
    return ItineraryState(
        session_id="sess-itin-test",
        trip_id=1,
        requirements={"origin": "北京", "destination": "大理", "depart_date": "2026-05-01",
                       "return_date": "2026-05-03", "people_count": 2},
        content_summary="## 已收集\n- 大理古城：步行游览",
        location_summary="## 已收集\n- 大理古城南门 [100.158,25.689]",
        user_memories=["[preference] 偏好文化类景点"],
        itinerary_days=[],
        is_complete=False,
    )


@patch("agents.itinerary.nodes.ChatAnthropic")
@patch("agents.itinerary.nodes.scratchpad")
def test_generate_itinerary_returns_days(mock_sp, mock_llm_class):
    mock_sp.get_collected_summary.return_value = "## 已收集\n- 大理古城"
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content=MOCK_ITINERARY)

    result = generate_itinerary_node(make_state())

    assert result["is_complete"] is True
    assert len(result["itinerary_days"]) == 1
    assert result["itinerary_days"][0]["day"] == 1


@patch("agents.itinerary.nodes.ChatAnthropic")
@patch("agents.itinerary.nodes.scratchpad")
def test_waypoints_in_output(mock_sp, mock_llm_class):
    mock_sp.get_collected_summary.return_value = ""
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content=MOCK_ITINERARY)

    result = generate_itinerary_node(make_state())

    wp = result["itinerary_days"][0]["waypoints"][0]
    assert "lng" in wp and "lat" in wp
    assert wp["lng"] == 100.158


@patch("agents.itinerary.nodes.ChatAnthropic")
@patch("agents.itinerary.nodes.scratchpad")
def test_invalid_json_returns_empty(mock_sp, mock_llm_class):
    mock_sp.get_collected_summary.return_value = ""
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="这是无效的 JSON 输出")

    result = generate_itinerary_node(make_state())
    assert result["is_complete"] is False
    assert result["itinerary_days"] == []
```

- [ ] **Step 6: 运行测试**

```bash
pytest tests/test_itinerary_agent.py -v
```

期望：3 passed

- [ ] **Step 7: 提交**

```bash
git add backend/agents/itinerary/ backend/tests/test_itinerary_agent.py
git commit -m "feat: add itinerary planning agent with waypoints output"
```

---

### Task 3: 行程 API

**Files:**
- Create: `backend/api/routes/itinerary.py`
- Modify: `backend/api/main.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_itinerary_api.py`：

```python
from tests.conftest import *  # noqa


def get_token_and_trip(client):
    client.post("/api/auth/register", json={
        "username": "itin_api_user", "email": "itin_api@test.com", "password": "pass1234"
    })
    login = client.post("/api/auth/login", json={"email": "itin_api@test.com", "password": "pass1234"})
    return login.json()["access_token"]


def test_get_itinerary_empty(client):
    token = get_token_and_trip(client)
    resp = client.get("/api/trips/999/itinerary", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code in (200, 404)


def test_get_itinerary_returns_list(client, db):
    from db.models.user import User
    from db.models.trip import Trip, Itinerary

    user = db.query(User).filter(User.email == "itin_api@test.com").first()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    db.add(trip)
    db.commit()

    itin = Itinerary(
        trip_id=trip.id,
        day_index=1,
        content={
            "day": 1,
            "date": "2026-05-01",
            "waypoints": [{"name": "大理古城", "lng": 100.158, "lat": 25.689, "type": "attraction"}],
            "schedule": {"morning": "游览", "afternoon": "骑行", "evening": "晚餐"},
        },
    )
    db.add(itin)
    db.commit()

    token = db.query(User).filter(User.email == "itin_api@test.com").first()
    login = client.post("/api/auth/login", json={"email": "itin_api@test.com", "password": "pass1234"})
    token_str = login.json()["access_token"]

    resp = client.get(f"/api/trips/{trip.id}/itinerary",
                      headers={"Authorization": f"Bearer {token_str}"})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert data[0]["day_index"] == 1
    assert "waypoints" in data[0]["content"]
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_itinerary_api.py -v
```

- [ ] **Step 3: 创建 api/routes/itinerary.py**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from db.models.user import User
from db.models.trip import Trip, Itinerary
from services.itinerary_store import ItineraryStore

router = APIRouter(tags=["itinerary"])


@router.get("/trips/{trip_id}/itinerary")
def get_itinerary(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    trip = db.query(Trip).filter(Trip.id == trip_id, Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    store = ItineraryStore(db)
    days = store.get_all_days(trip_id)
    return [
        {"id": d.id, "day_index": d.day_index, "date": str(d.date) if d.date else None, "content": d.content}
        for d in days
    ]
```

- [ ] **Step 4: 注册路由**

在 `backend/api/main.py` 追加：

```python
from api.routes import auth, chat, itinerary   # 修改 import

app.include_router(itinerary.router, prefix="/api")  # 新增
```

- [ ] **Step 5: 运行测试**

```bash
pytest tests/test_itinerary_api.py -v
```

期望：2 passed

- [ ] **Step 6: 提交**

```bash
git add backend/api/routes/itinerary.py backend/api/main.py backend/tests/test_itinerary_api.py
git commit -m "feat: add itinerary REST API endpoint"
```

---

### Task 4: 行程编辑 Agent

**Files:**
- Create: `backend/agents/editor/state.py`
- Create: `backend/agents/editor/nodes.py`
- Create: `backend/agents/editor/graph.py`

- [ ] **Step 1: 创建 state.py**

```python
from typing import TypedDict


class EditorState(TypedDict):
    session_id: str
    trip_id: int
    user_instruction: str       # 如"把第2天下午改成去苍山"
    current_itinerary: list[dict]
    updated_days: list[dict]    # 需要更新的天（可能只有1天）
    a2ui_updates: list[dict]    # A2UI updateComponents 指令
    is_complete: bool
```

- [ ] **Step 2: 创建 nodes.py**

```python
import json
import re
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from agents.editor.state import EditorState
from config.settings import get_settings

settings = get_settings()

EDIT_PROMPT = """你是旅行行程编辑助手。用户想修改以下行程。

当前完整行程：
{current_itinerary}

用户修改指令：{instruction}

请只输出需要修改的天的 JSON 数组（未修改的天不要输出），格式与原行程完全相同。
同时输出 A2UI updateComponents 指令。

输出格式：
{{
  "updated_days": [{{...修改后的某天数据...}}],
  "a2ui_updates": [
    {{
      "id": "day-N",
      "type": "ItineraryCard",
      "props": {{修改后的 props}}
    }}
  ]
}}
"""


def edit_itinerary_node(state: EditorState) -> dict:
    llm = ChatAnthropic(
        model="claude-opus-4-5",
        api_key=settings.anthropic_api_key,
        max_tokens=4096,
    )

    prompt = EDIT_PROMPT.format(
        current_itinerary=json.dumps(state["current_itinerary"], ensure_ascii=False, indent=2),
        instruction=state["user_instruction"],
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    raw = response.content

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        parsed = json.loads(match.group()) if match else {"updated_days": [], "a2ui_updates": []}

    return {
        "updated_days": parsed.get("updated_days", []),
        "a2ui_updates": parsed.get("a2ui_updates", []),
        "is_complete": True,
    }
```

- [ ] **Step 3: 创建 graph.py**

```python
from langgraph.graph import StateGraph, END
from agents.editor.state import EditorState
from agents.editor.nodes import edit_itinerary_node


def build_editor_graph():
    graph = StateGraph(EditorState)
    graph.add_node("edit_itinerary", edit_itinerary_node)
    graph.set_entry_point("edit_itinerary")
    graph.add_edge("edit_itinerary", END)
    return graph.compile()


editor_graph = build_editor_graph()
```

- [ ] **Step 4: 写测试**

新建 `backend/tests/test_editor_agent.py`：

```python
from unittest.mock import patch, MagicMock
from agents.editor.nodes import edit_itinerary_node
from agents.editor.state import EditorState

CURRENT_ITINERARY = [
    {
        "day": 1, "date": "2026-05-01",
        "waypoints": [{"name": "大理古城", "lng": 100.158, "lat": 25.689, "type": "attraction"}],
        "schedule": {"morning": "游览古城", "afternoon": "环洱海骑行", "evening": "洋人街晚餐"},
    }
]

MOCK_RESPONSE = '''{
  "updated_days": [{
    "day": 1, "date": "2026-05-01",
    "waypoints": [{"name": "苍山", "lng": 100.103, "lat": 25.702, "type": "attraction"}],
    "schedule": {"morning": "游览古城", "afternoon": "苍山索道", "evening": "洋人街晚餐"}
  }],
  "a2ui_updates": [{"id": "day-1", "type": "ItineraryCard", "props": {"day": 1}}]
}'''


@patch("agents.editor.nodes.ChatAnthropic")
def test_edit_updates_correct_day(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content=MOCK_RESPONSE)

    state = EditorState(
        session_id="sess-edit",
        trip_id=1,
        user_instruction="把第1天下午改成去苍山索道",
        current_itinerary=CURRENT_ITINERARY,
        updated_days=[],
        a2ui_updates=[],
        is_complete=False,
    )
    result = edit_itinerary_node(state)

    assert result["is_complete"] is True
    assert len(result["updated_days"]) == 1
    assert result["updated_days"][0]["schedule"]["afternoon"] == "苍山索道"
    assert len(result["a2ui_updates"]) == 1


@patch("agents.editor.nodes.ChatAnthropic")
def test_edit_invalid_json_returns_empty(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="invalid")

    state = EditorState(
        session_id="sess-edit-2", trip_id=1,
        user_instruction="修改行程", current_itinerary=[],
        updated_days=[], a2ui_updates=[], is_complete=False,
    )
    result = edit_itinerary_node(state)
    assert result["updated_days"] == []
    assert result["a2ui_updates"] == []
```

- [ ] **Step 5: 运行测试**

```bash
pytest tests/test_editor_agent.py -v
```

期望：2 passed

- [ ] **Step 6: 提交**

```bash
git add backend/agents/editor/ backend/tests/test_editor_agent.py
git commit -m "feat: add itinerary editor agent with A2UI incremental update"
```

---

### Task 5: 前端行程展示（ItineraryCard + ItineraryMapView）

**Files:**
- Create: `frontend/src/components/a2ui/catalog/ItineraryCard.tsx`
- Create: `frontend/src/components/a2ui/catalog/ItineraryMapView.tsx`
- Create: `frontend/src/store/itineraryStore.ts`
- Create: `frontend/src/pages/ItineraryPage.tsx`
- Modify: `frontend/index.html`（加载高德 JS SDK）
- Modify: `frontend/src/components/a2ui/A2UIRenderer.tsx`

- [ ] **Step 1: 在 index.html 加载高德地图 JS SDK**

在 `frontend/index.html` 的 `<head>` 中追加：

```html
<script>
  window._AMapSecurityConfig = {
    securityJsCode: '',
  }
</script>
<script src="https://webapi.amap.com/maps?v=2.0&key=%VITE_AMAP_JS_KEY%&plugin=AMap.Polyline,AMap.Marker"></script>
```

> 注意：Vite 不会替换 index.html 中的 `%VAR%`，需改用 `vite-plugin-html` 或直接在 JS 运行时读取。更新 `vite.config.ts`：

```typescript
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd());
  return {
    plugins: [react()],
    define: {
      __AMAP_JS_KEY__: JSON.stringify(env.VITE_AMAP_JS_KEY),
    },
  };
});
```

在 `frontend/src/main.tsx` 的最顶部动态插入 SDK：

```typescript
const amapKey = (window as any).__AMAP_JS_KEY__ ?? import.meta.env.VITE_AMAP_JS_KEY;
const script = document.createElement("script");
script.src = `https://webapi.amap.com/maps?v=2.0&key=${amapKey}&plugin=AMap.Polyline,AMap.Marker`;
document.head.appendChild(script);
```

- [ ] **Step 2: 创建 ItineraryCard.tsx**

```typescript
interface Waypoint {
  name: string;
  lng: number;
  lat: number;
  type: string;
}

interface Schedule {
  morning: string;
  afternoon: string;
  evening: string;
}

interface Meals {
  breakfast: string;
  lunch: string;
  dinner: string;
}

interface ItineraryCardProps {
  day: number;
  date: string;
  waypoints: Waypoint[];
  schedule: Schedule;
  meals?: Meals;
  accommodation?: string;
  tips?: string;
}

const TYPE_ICON: Record<string, string> = {
  attraction: "🏛️",
  food: "🍜",
  hotel: "🏨",
  transport: "🚌",
};

export function ItineraryCard({
  day, date, waypoints, schedule, meals, accommodation, tips
}: ItineraryCardProps) {
  return (
    <div style={{
      border: "1px solid #e8e8e8", borderRadius: 12, padding: 20,
      marginBottom: 16, background: "#fff", boxShadow: "0 2px 8px rgba(0,0,0,0.06)"
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
        <h3 style={{ margin: 0, color: "#1677ff" }}>第 {day} 天</h3>
        <span style={{ color: "#888", fontSize: 14 }}>{date}</span>
      </div>

      {/* 通行点 */}
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 12 }}>
        {waypoints.map((wp, i) => (
          <span key={i} style={{
            padding: "2px 10px", borderRadius: 12,
            background: "#f0f7ff", color: "#1677ff", fontSize: 13
          }}>
            {TYPE_ICON[wp.type] ?? "📍"} {wp.name}
          </span>
        ))}
      </div>

      {/* 日程 */}
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {schedule.morning && (
          <div><span style={{ color: "#faad14" }}>🌅 上午</span> {schedule.morning}</div>
        )}
        {schedule.afternoon && (
          <div><span style={{ color: "#52c41a" }}>☀️ 下午</span> {schedule.afternoon}</div>
        )}
        {schedule.evening && (
          <div><span style={{ color: "#722ed1" }}>🌙 晚上</span> {schedule.evening}</div>
        )}
      </div>

      {meals && (
        <div style={{ marginTop: 10, padding: "8px 12px", background: "#fafafa", borderRadius: 8, fontSize: 13 }}>
          🍳 {meals.breakfast} · 🍱 {meals.lunch} · 🍷 {meals.dinner}
        </div>
      )}

      {accommodation && (
        <div style={{ marginTop: 8, fontSize: 13, color: "#555" }}>🏨 住宿：{accommodation}</div>
      )}

      {tips && (
        <div style={{ marginTop: 8, fontSize: 12, color: "#888", fontStyle: "italic" }}>
          💡 {tips}
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 3: 创建 ItineraryMapView.tsx**

```typescript
import { useEffect, useRef } from "react";

interface Waypoint {
  name: string;
  lng: number;
  lat: number;
  type: string;
}

interface DayRoute {
  day: number;
  date: string;
  waypoints: Waypoint[];
}

interface Props {
  days: DayRoute[];
  activeDayIndex: number;   // 当前展示的天（从 1 开始）
}

declare const AMap: any;

const TYPE_COLOR: Record<string, string> = {
  attraction: "#1677ff",
  food:       "#fa8c16",
  hotel:      "#52c41a",
  transport:  "#8c8c8c",
};

export function ItineraryMapView({ days, activeDayIndex }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<any>(null);

  useEffect(() => {
    if (!containerRef.current || typeof AMap === "undefined") return;
    mapRef.current = new AMap.Map(containerRef.current, {
      zoom: 12,
      center: [100.158, 25.689],
    });
    return () => mapRef.current?.destroy();
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || typeof AMap === "undefined") return;

    map.clearMap();

    const activeDay = days.find((d) => d.day === activeDayIndex);
    if (!activeDay || activeDay.waypoints.length === 0) return;

    const path = activeDay.waypoints.map((wp) => [wp.lng, wp.lat]);

    // 绘制路线
    new AMap.Polyline({
      path,
      strokeColor: "#1677ff",
      strokeWeight: 4,
      strokeOpacity: 0.8,
      map,
    });

    // 绘制标记点
    activeDay.waypoints.forEach((wp, idx) => {
      const marker = new AMap.Marker({
        position: [wp.lng, wp.lat],
        title: wp.name,
        map,
        label: {
          content: `<div style="
            background:${TYPE_COLOR[wp.type] ?? "#1677ff"};
            color:#fff;padding:2px 8px;border-radius:10px;
            font-size:12px;white-space:nowrap;
          ">${idx + 1}. ${wp.name}</div>`,
          offset: new AMap.Pixel(0, -30),
        },
      });
    });

    // 自适应视野
    map.setFitView();
  }, [days, activeDayIndex]);

  return (
    <div
      ref={containerRef}
      style={{ width: "100%", height: 400, borderRadius: 12, overflow: "hidden" }}
    />
  );
}
```

- [ ] **Step 4: 创建 itineraryStore.ts**

```typescript
import { create } from "zustand";
import client from "../api/client";

interface Waypoint {
  name: string;
  lng: number;
  lat: number;
  type: string;
}

interface DayContent {
  day: number;
  date: string;
  waypoints: Waypoint[];
  schedule: { morning: string; afternoon: string; evening: string };
  meals?: { breakfast: string; lunch: string; dinner: string };
  accommodation?: string;
  tips?: string;
}

interface ItineraryDay {
  id: number;
  day_index: number;
  date: string | null;
  content: DayContent;
}

interface ItineraryState {
  days: ItineraryDay[];
  activeDayIndex: number;
  isLoading: boolean;
  fetchItinerary: (tripId: number) => Promise<void>;
  setActiveDay: (dayIndex: number) => void;
  applyA2UIUpdates: (updates: Array<{ id: string; type: string; props: Record<string, unknown> }>) => void;
}

export const useItineraryStore = create<ItineraryState>((set, get) => ({
  days: [],
  activeDayIndex: 1,
  isLoading: false,

  fetchItinerary: async (tripId: number) => {
    set({ isLoading: true });
    const { data } = await client.get(`/api/trips/${tripId}/itinerary`);
    set({ days: data, isLoading: false, activeDayIndex: data[0]?.day_index ?? 1 });
  },

  setActiveDay: (dayIndex) => set({ activeDayIndex: dayIndex }),

  applyA2UIUpdates: (updates) => {
    const { days } = get();
    const updatedDays = days.map((day) => {
      const update = updates.find((u) => u.id === `day-${day.day_index}`);
      if (!update) return day;
      return { ...day, content: { ...day.content, ...(update.props as Partial<DayContent>) } };
    });
    set({ days: updatedDays });
  },
}));
```

- [ ] **Step 5: 更新 A2UIRenderer.tsx 注册新组件**

在 `CATALOG` 中追加：

```typescript
import { ItineraryCard } from "./catalog/ItineraryCard";
import { ItineraryMapView } from "./catalog/ItineraryMapView";

const CATALOG: Record<string, React.ComponentType<Record<string, unknown>>> = {
  // ...原有组件...
  ItineraryCard: ItineraryCard as React.ComponentType<Record<string, unknown>>,
  ItineraryMapView: ItineraryMapView as React.ComponentType<Record<string, unknown>>,
};
```

- [ ] **Step 6: 创建 ItineraryPage.tsx**

```typescript
import { useEffect } from "react";
import { useItineraryStore } from "../store/itineraryStore";
import { ItineraryCard } from "../components/a2ui/catalog/ItineraryCard";
import { ItineraryMapView } from "../components/a2ui/catalog/ItineraryMapView";

interface Props {
  tripId: number;
}

export function ItineraryPage({ tripId }: Props) {
  const { days, activeDayIndex, isLoading, fetchItinerary, setActiveDay } = useItineraryStore();

  useEffect(() => {
    fetchItinerary(tripId);
  }, [tripId]);

  if (isLoading) return <div style={{ textAlign: "center", padding: 40 }}>加载行程中...</div>;
  if (days.length === 0) return <div style={{ textAlign: "center", padding: 40 }}>暂无行程数据</div>;

  const mapDays = days.map((d) => ({
    day: d.day_index,
    date: d.date ?? "",
    waypoints: d.content.waypoints ?? [],
  }));

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 24 }}>
      <h1>我的旅行行程</h1>

      {/* 地图 */}
      <ItineraryMapView days={mapDays} activeDayIndex={activeDayIndex} />

      {/* 天数切换 Tab */}
      <div style={{ display: "flex", gap: 8, margin: "16px 0", flexWrap: "wrap" }}>
        {days.map((d) => (
          <button
            key={d.day_index}
            onClick={() => setActiveDay(d.day_index)}
            style={{
              padding: "6px 16px", borderRadius: 20,
              background: activeDayIndex === d.day_index ? "#1677ff" : "#f0f0f0",
              color: activeDayIndex === d.day_index ? "#fff" : "#333",
              border: "none", cursor: "pointer",
            }}
          >
            第 {d.day_index} 天
          </button>
        ))}
      </div>

      {/* 行程卡片列表 */}
      {days.map((d) => (
        <ItineraryCard
          key={d.id}
          day={d.day_index}
          date={d.date ?? ""}
          waypoints={d.content.waypoints ?? []}
          schedule={d.content.schedule}
          meals={d.content.meals}
          accommodation={d.content.accommodation}
          tips={d.content.tips}
        />
      ))}
    </div>
  );
}
```

- [ ] **Step 7: 启动验证**

```bash
cd frontend && npm run dev
```

打开 http://localhost:5173，期望：高德地图正确加载，行程卡片展示通行点标签，地图上有 Marker 和 Polyline 路线，切换天数时地图路线更新

- [ ] **Step 8: 提交**

```bash
git add frontend/src/
git commit -m "feat: add itinerary map view with Amap Marker+Polyline and day cards"
```

---

### Task 6: 全量测试验证

- [ ] **Step 1: 运行所有后端测试**

```bash
cd backend && pytest -v --tb=short
```

期望：全部 passed

- [ ] **Step 2: 提交最终状态**

```bash
git add -A && git commit -m "chore: plan 4 complete - itinerary agent, map view, editor agent all passing"
```
