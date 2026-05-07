# Plan 3: 信息收集子图（内容/地点 Agent + 动态 Fork + Scratchpad）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现信息收集并行子图：内容 Agent（Google 搜索 + 马蜂窝/穷游/大众点评）和地点 Agent（高德 POI），两者均支持按片区动态 fork 子 Agent 并行搜索，结果写入 scratchpad 文件，同步持久化到 agent_memories 表。

**Architecture:** LangGraph `Send()` API 实现动态 fork，主编排 Supervisor 通过 `StateGraph` 并行调度信息收集子图；Scratchpad 写入本地文件系统（`/tmp/sessions/{session_id}/`），摘要同步写入 MySQL agent_memories。

**Tech Stack:** LangGraph Send API, langchain-anthropic, httpx（高德 API/Serper），aiofiles

**前置条件:** Plan 2 全部完成（需求澄清 Agent 可正常运行，session 可持久化）

---

## 文件结构

```
backend/
  requirements.txt                      # 新增 httpx, aiofiles
  agents/
    supervisor/
      __init__.py
      graph.py                          # 主编排 Supervisor 图
      state.py                          # SupervisorState
    info_collection/
      __init__.py
      state.py                          # InfoCollectionState
      content/
        __init__.py
        agent.py                        # 内容 Agent 节点（搜索 + 汇总）
        fork_agent.py                   # 片区子 Agent 节点
      location/
        __init__.py
        agent.py                        # 地点 Agent 节点（高德 POI）
        fork_agent.py                   # 片区子 Agent 节点
      graph.py                          # 信息收集子图（并行 + fork）
    scratchpad/
      __init__.py
      manager.py                        # Scratchpad 读写管理
  services/
    search.py                           # Serper Google 搜索封装
    amap.py                             # 高德 POI API 封装
    memory_store.py                     # AgentMemory 写入服务
  tests/
    test_scratchpad.py
    test_search_service.py
    test_amap_service.py
    test_content_agent.py
    test_location_agent.py
    test_info_collection_graph.py
```

---

### Task 1: 新增依赖

**Files:**
- Modify: `backend/requirements.txt`

- [ ] **Step 1: 追加依赖**

```
httpx==0.27.2
aiofiles==24.1.0
```

- [ ] **Step 2: 安装**

```bash
cd backend && pip install -r requirements.txt
```

- [ ] **Step 3: 提交**

```bash
git add backend/requirements.txt
git commit -m "chore: add httpx and aiofiles dependencies"
```

---

### Task 2: Scratchpad 管理器

**Files:**
- Create: `backend/agents/scratchpad/manager.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_scratchpad.py`：

```python
import pytest, os, asyncio
from agents.scratchpad.manager import ScratchpadManager


@pytest.fixture
def manager(tmp_path):
    return ScratchpadManager(base_dir=str(tmp_path))


def test_write_and_read(manager):
    manager.write("sess-001", "content_agent", "## 已收集\n- 大理古城：适合步行游览")
    content = manager.read("sess-001", "content_agent")
    assert "大理古城" in content


def test_append(manager):
    manager.write("sess-002", "content_agent", "## 已收集\n")
    manager.append("sess-002", "content_agent", "- 洱海：推荐骑行环湖\n")
    content = manager.read("sess-002", "content_agent")
    assert "洱海" in content


def test_read_nonexistent_returns_empty(manager):
    result = manager.read("sess-999", "content_agent")
    assert result == ""


def test_get_summary_section(manager):
    manager.write("sess-003", "content_agent",
        "## 已收集\n- 景点A\n- 景点B\n\n## 待收集\n- [ ] 餐饮\n")
    summary = manager.get_collected_summary("sess-003", "content_agent")
    assert "景点A" in summary
    assert "待收集" not in summary
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_scratchpad.py -v
```

期望：`ImportError`

- [ ] **Step 3: 实现 scratchpad/manager.py**

```python
import os


class ScratchpadManager:
    def __init__(self, base_dir: str = "/tmp/awesome-trip-sessions"):
        self.base_dir = base_dir

    def _path(self, session_id: str, agent_type: str) -> str:
        session_dir = os.path.join(self.base_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        return os.path.join(session_dir, f"{agent_type}.md")

    def write(self, session_id: str, agent_type: str, content: str) -> None:
        with open(self._path(session_id, agent_type), "w", encoding="utf-8") as f:
            f.write(content)

    def append(self, session_id: str, agent_type: str, content: str) -> None:
        with open(self._path(session_id, agent_type), "a", encoding="utf-8") as f:
            f.write(content)

    def read(self, session_id: str, agent_type: str) -> str:
        path = self._path(session_id, agent_type)
        if not os.path.exists(path):
            return ""
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def get_collected_summary(self, session_id: str, agent_type: str) -> str:
        """只返回 '## 已收集' 部分，用于注入 Agent context"""
        content = self.read(session_id, agent_type)
        if "## 已收集" not in content:
            return content
        start = content.index("## 已收集")
        end = content.index("## 待收集") if "## 待收集" in content else len(content)
        return content[start:end].strip()


scratchpad = ScratchpadManager()
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_scratchpad.py -v
```

期望：4 passed

- [ ] **Step 5: 提交**

```bash
git add backend/agents/scratchpad/ backend/tests/test_scratchpad.py
git commit -m "feat: add scratchpad manager for agent context externalization"
```

---

### Task 3: 搜索服务（Serper）

**Files:**
- Create: `backend/services/search.py`

- [ ] **Step 1: 写测试（mock HTTP）**

新建 `backend/tests/test_search_service.py`：

```python
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from services.search import SearchService


@pytest.mark.asyncio
async def test_search_returns_results():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "organic": [
            {"title": "大理旅游攻略", "snippet": "大理古城是云南的著名景点", "link": "http://example.com/1"},
            {"title": "洱海骑行", "snippet": "环洱海骑行路线推荐", "link": "http://example.com/2"},
        ]
    }
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_response):
        service = SearchService(api_key="test-key")
        results = await service.search("大理旅游攻略")

    assert len(results) == 2
    assert results[0]["title"] == "大理旅游攻略"
    assert "snippet" in results[0]
    assert "link" in results[0]


@pytest.mark.asyncio
async def test_search_empty_key_returns_empty():
    service = SearchService(api_key="")
    results = await service.search("大理")
    assert results == []
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_search_service.py -v
```

- [ ] **Step 3: 实现 services/search.py**

```python
import httpx
from config.settings import get_settings

settings = get_settings()


class SearchService:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.serper_api_key
        self.url = "https://google.serper.dev/search"

    async def search(self, query: str, num: int = 10) -> list[dict]:
        if not self.api_key:
            return []
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                self.url,
                headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
                json={"q": query, "num": num, "gl": "cn", "hl": "zh-cn"},
            )
            resp.raise_for_status()
            data = resp.json()
            return [
                {"title": r.get("title", ""), "snippet": r.get("snippet", ""), "link": r.get("link", "")}
                for r in data.get("organic", [])
            ]
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_search_service.py -v
```

期望：2 passed

- [ ] **Step 5: 提交**

```bash
git add backend/services/search.py backend/tests/test_search_service.py
git commit -m "feat: add Serper Google search service"
```

---

### Task 4: 高德 POI 服务

**Files:**
- Create: `backend/services/amap.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_amap_service.py`：

```python
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from services.amap import AmapService


@pytest.mark.asyncio
async def test_search_poi_returns_results():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "status": "1",
        "pois": [
            {
                "name": "大理古城",
                "location": "100.158,25.689",
                "type": "旅游景点",
                "biz_ext": {"rating": "4.8"},
            }
        ],
    }
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_response):
        service = AmapService(api_key="test-key")
        results = await service.search_poi("大理古城", city="大理")

    assert len(results) == 1
    assert results[0]["name"] == "大理古城"
    assert results[0]["lng"] == 100.158
    assert results[0]["lat"] == 25.689


@pytest.mark.asyncio
async def test_search_poi_empty_key_returns_empty():
    service = AmapService(api_key="")
    results = await service.search_poi("大理")
    assert results == []
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_amap_service.py -v
```

- [ ] **Step 3: 实现 services/amap.py**

```python
import httpx
from config.settings import get_settings

settings = get_settings()


class AmapService:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.amap_api_key
        self.base_url = "https://restapi.amap.com/v3"

    async def search_poi(self, keywords: str, city: str = "", poi_type: str = "") -> list[dict]:
        if not self.api_key:
            return []
        params = {
            "key": self.api_key,
            "keywords": keywords,
            "city": city,
            "types": poi_type,
            "output": "json",
            "offset": 20,
            "extensions": "all",
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{self.base_url}/place/text", params=params)
            resp.raise_for_status()
            data = resp.json()

        if data.get("status") != "1":
            return []

        results = []
        for poi in data.get("pois", []):
            loc = poi.get("location", "").split(",")
            if len(loc) != 2:
                continue
            results.append({
                "name": poi.get("name", ""),
                "lng": float(loc[0]),
                "lat": float(loc[1]),
                "type": poi.get("type", ""),
                "rating": poi.get("biz_ext", {}).get("rating", ""),
                "address": poi.get("address", ""),
            })
        return results
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_amap_service.py -v
```

期望：2 passed

- [ ] **Step 5: 提交**

```bash
git add backend/services/amap.py backend/tests/test_amap_service.py
git commit -m "feat: add Amap POI search service"
```

---

### Task 5: AgentMemory 持久化服务

**Files:**
- Create: `backend/services/memory_store.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_memory_store.py`：

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.memory import AgentMemory
from services.memory_store import MemoryStore


@pytest.fixture(scope="module")
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()


def test_save_raw(db):
    store = MemoryStore(db)
    mem = store.save_raw(session_id="s1", agent_type="content", content="大理攻略内容", token_count=100)
    assert mem.id is not None
    assert mem.type == "raw"


def test_save_summary(db):
    store = MemoryStore(db)
    raw1 = store.save_raw("s2", "content", "原始内容1", 50)
    raw2 = store.save_raw("s2", "content", "原始内容2", 50)
    summary = store.save_summary("s2", "content", "摘要内容", raw1.id, raw2.id)
    assert summary.type == "summary"
    assert summary.covers_from == raw1.id
    assert summary.covers_to == raw2.id


def test_get_context(db):
    store = MemoryStore(db)
    store.save_raw("s3", "content", "原始A", 30)
    summary = store.save_summary("s3", "content", "摘要X", 1, 1)
    store.save_raw("s3", "content", "原始B（summary后）", 30)
    context = store.get_context("s3", "content")
    assert "摘要X" in context
    assert "原始B" in context
    assert "原始A" not in context  # 已被 summary 覆盖
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_memory_store.py -v
```

- [ ] **Step 3: 实现 services/memory_store.py**

```python
from sqlalchemy.orm import Session
from db.models.memory import AgentMemory


class MemoryStore:
    def __init__(self, db: Session):
        self.db = db

    def save_raw(self, session_id: str, agent_type: str, content: str, token_count: int = 0) -> AgentMemory:
        mem = AgentMemory(
            session_id=session_id,
            agent_type=agent_type,
            type="raw",
            content=content,
            token_count=token_count,
        )
        self.db.add(mem)
        self.db.commit()
        self.db.refresh(mem)
        return mem

    def save_summary(
        self, session_id: str, agent_type: str, content: str,
        covers_from: int, covers_to: int
    ) -> AgentMemory:
        mem = AgentMemory(
            session_id=session_id,
            agent_type=agent_type,
            type="summary",
            content=content,
            covers_from=covers_from,
            covers_to=covers_to,
        )
        self.db.add(mem)
        self.db.commit()
        self.db.refresh(mem)
        return mem

    def get_context(self, session_id: str, agent_type: str) -> str:
        """返回最新 summary + 其后所有 raw，用于注入 Agent context"""
        latest_summary = (
            self.db.query(AgentMemory)
            .filter(
                AgentMemory.session_id == session_id,
                AgentMemory.agent_type == agent_type,
                AgentMemory.type == "summary",
            )
            .order_by(AgentMemory.id.desc())
            .first()
        )

        parts = []
        if latest_summary:
            parts.append(f"[历史摘要]\n{latest_summary.content}")
            raws = (
                self.db.query(AgentMemory)
                .filter(
                    AgentMemory.session_id == session_id,
                    AgentMemory.agent_type == agent_type,
                    AgentMemory.type == "raw",
                    AgentMemory.id > latest_summary.covers_to,
                )
                .order_by(AgentMemory.id.asc())
                .all()
            )
        else:
            raws = (
                self.db.query(AgentMemory)
                .filter(
                    AgentMemory.session_id == session_id,
                    AgentMemory.agent_type == agent_type,
                    AgentMemory.type == "raw",
                )
                .order_by(AgentMemory.id.asc())
                .all()
            )

        for r in raws:
            parts.append(r.content)

        return "\n\n".join(parts)
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_memory_store.py -v
```

期望：3 passed

- [ ] **Step 5: 提交**

```bash
git add backend/services/memory_store.py backend/tests/test_memory_store.py
git commit -m "feat: add agent memory store with summary/raw context management"
```

---

### Task 6: 内容 Agent + 动态 Fork

**Files:**
- Create: `backend/agents/info_collection/state.py`
- Create: `backend/agents/info_collection/content/fork_agent.py`
- Create: `backend/agents/info_collection/content/agent.py`

- [ ] **Step 1: 创建 info_collection/state.py**

```python
from typing import TypedDict, Annotated
import operator


class ZoneSearchInput(TypedDict):
    session_id: str
    zone_name: str        # 片区名称，如"大理古城"
    destination: str      # 目的地，如"大理"
    search_type: str      # "content" | "location"


class ZoneSearchResult(TypedDict):
    zone_name: str
    results: list[dict]


class InfoCollectionState(TypedDict):
    session_id: str
    destination: str
    zones: list[str]                                          # Agent 识别的片区列表
    content_results: Annotated[list[ZoneSearchResult], operator.add]  # 并行汇总
    location_results: Annotated[list[ZoneSearchResult], operator.add]
    is_complete: bool
```

- [ ] **Step 2: 创建 content/fork_agent.py**

```python
import asyncio
from agents.info_collection.state import ZoneSearchInput, ZoneSearchResult
from agents.scratchpad.manager import scratchpad
from services.search import SearchService

search_service = SearchService()


def content_fork_node(input: ZoneSearchInput) -> dict:
    """片区子 Agent：搜索单个片区的内容，写入 scratchpad"""
    zone = input["zone_name"]
    destination = input["destination"]
    session_id = input["session_id"]

    queries = [
        f"{destination} {zone} 旅游攻略",
        f"{destination} {zone} 景点推荐",
        f"{destination} {zone} 美食推荐",
    ]

    all_results = []
    for query in queries:
        results = asyncio.get_event_loop().run_until_complete(search_service.search(query, num=5))
        all_results.extend(results)

    # 生成摘要写入 scratchpad
    summary_lines = [f"\n### {zone}"]
    for r in all_results[:6]:
        summary_lines.append(f"- [{r['title']}]({r['link']}): {r['snippet'][:80]}")

    scratchpad.append(session_id, "content_agent", "\n".join(summary_lines) + "\n")

    return {"zone_name": zone, "results": all_results}
```

- [ ] **Step 3: 创建 content/agent.py**

```python
import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import Send
from agents.info_collection.state import InfoCollectionState
from agents.scratchpad.manager import scratchpad
from config.settings import get_settings

settings = get_settings()

ZONE_DETECT_PROMPT = """你是旅行规划助手。目的地：{destination}

请分析该目的地，识别出 2-5 个值得独立搜索的片区或主题（如景区、古镇、湖泊、美食街等）。
只输出 JSON 数组，例如：["大理古城", "洱海", "苍山", "双廊古镇"]
不要输出其他内容。"""


def detect_zones_node(state: InfoCollectionState) -> dict:
    """分析目的地，识别片区列表"""
    llm = ChatAnthropic(model="claude-haiku-4-5", api_key=settings.anthropic_api_key, max_tokens=256)
    resp = llm.invoke([
        SystemMessage(content=ZONE_DETECT_PROMPT.format(destination=state["destination"]))
    ])
    try:
        zones = json.loads(resp.content)
    except Exception:
        zones = [state["destination"]]

    # 初始化 scratchpad
    scratchpad.write(state["session_id"], "content_agent",
        f"# {state['destination']} 内容收集\n\n## 已收集\n\n## 待收集\n"
        + "\n".join(f"- [ ] {z}" for z in zones) + "\n"
    )

    return {"zones": zones}


def fork_content_search(state: InfoCollectionState) -> list[Send]:
    """动态 fork：为每个片区发送并行搜索任务"""
    return [
        Send("content_fork", {
            "session_id": state["session_id"],
            "zone_name": zone,
            "destination": state["destination"],
            "search_type": "content",
        })
        for zone in state["zones"]
    ]


def collect_content_results(state: InfoCollectionState) -> dict:
    """汇总所有片区结果，标记完成"""
    return {"is_complete": True}
```

- [ ] **Step 4: 写内容 Agent 测试**

新建 `backend/tests/test_content_agent.py`：

```python
import pytest
from unittest.mock import patch, MagicMock
from agents.info_collection.content.agent import detect_zones_node
from agents.info_collection.state import InfoCollectionState


def make_state(destination: str) -> InfoCollectionState:
    return InfoCollectionState(
        session_id="sess-test",
        destination=destination,
        zones=[],
        content_results=[],
        location_results=[],
        is_complete=False,
    )


@patch("agents.info_collection.content.agent.ChatAnthropic")
def test_detect_zones_returns_list(mock_llm_class, tmp_path):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='["大理古城", "洱海", "苍山"]')

    with patch("agents.info_collection.content.agent.scratchpad") as mock_sp:
        state = make_state("大理")
        result = detect_zones_node(state)

    assert result["zones"] == ["大理古城", "洱海", "苍山"]


@patch("agents.info_collection.content.agent.ChatAnthropic")
def test_detect_zones_fallback_on_invalid_json(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="invalid json")

    with patch("agents.info_collection.content.agent.scratchpad"):
        state = make_state("大理")
        result = detect_zones_node(state)

    assert result["zones"] == ["大理"]  # fallback 到目的地本身
```

- [ ] **Step 5: 运行测试**

```bash
pytest tests/test_content_agent.py -v
```

期望：2 passed

- [ ] **Step 6: 提交**

```bash
git add backend/agents/info_collection/ backend/tests/test_content_agent.py
git commit -m "feat: add content agent with dynamic zone fork"
```

---

### Task 7: 地点 Agent + 动态 Fork

**Files:**
- Create: `backend/agents/info_collection/location/fork_agent.py`
- Create: `backend/agents/info_collection/location/agent.py`

- [ ] **Step 1: 创建 location/fork_agent.py**

```python
import asyncio
from agents.info_collection.state import ZoneSearchInput
from agents.scratchpad.manager import scratchpad
from services.amap import AmapService

amap_service = AmapService()


def location_fork_node(input: ZoneSearchInput) -> dict:
    """片区子 Agent：查询单个片区的 POI，写入 scratchpad"""
    zone = input["zone_name"]
    session_id = input["session_id"]
    city = input["destination"]

    pois = asyncio.get_event_loop().run_until_complete(
        amap_service.search_poi(zone, city=city)
    )

    summary_lines = [f"\n### {zone} POI"]
    for poi in pois[:8]:
        summary_lines.append(
            f"- {poi['name']} ({poi['type']}) "
            f"[{poi['lng']},{poi['lat']}] 评分:{poi.get('rating', 'N/A')}"
        )

    scratchpad.append(session_id, "location_agent", "\n".join(summary_lines) + "\n")

    return {"zone_name": zone, "results": pois}
```

- [ ] **Step 2: 创建 location/agent.py**

```python
from langgraph.types import Send
from agents.info_collection.state import InfoCollectionState
from agents.scratchpad.manager import scratchpad


def init_location_scratchpad(state: InfoCollectionState) -> dict:
    """初始化地点 scratchpad（复用内容 Agent 已识别的 zones）"""
    scratchpad.write(state["session_id"], "location_agent",
        f"# {state['destination']} POI 收集\n\n## 已收集\n\n## 待收集\n"
        + "\n".join(f"- [ ] {z}" for z in state["zones"]) + "\n"
    )
    return {}


def fork_location_search(state: InfoCollectionState) -> list[Send]:
    """动态 fork：为每个片区并行查询 POI"""
    return [
        Send("location_fork", {
            "session_id": state["session_id"],
            "zone_name": zone,
            "destination": state["destination"],
            "search_type": "location",
        })
        for zone in state["zones"]
    ]
```

- [ ] **Step 3: 写地点 Agent 测试**

新建 `backend/tests/test_location_agent.py`：

```python
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from agents.info_collection.location.fork_agent import location_fork_node
from agents.info_collection.state import ZoneSearchInput


def make_input(zone: str) -> ZoneSearchInput:
    return ZoneSearchInput(
        session_id="sess-loc-test",
        zone_name=zone,
        destination="大理",
        search_type="location",
    )


@patch("agents.info_collection.location.fork_agent.amap_service")
@patch("agents.info_collection.location.fork_agent.scratchpad")
def test_location_fork_writes_scratchpad(mock_sp, mock_amap):
    mock_amap.search_poi = AsyncMock(return_value=[
        {"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "旅游景点", "rating": "4.8"}
    ])

    result = location_fork_node(make_input("大理古城"))

    assert result["zone_name"] == "大理古城"
    assert len(result["results"]) == 1
    assert result["results"][0]["name"] == "大理古城南门"
    mock_sp.append.assert_called_once()
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_location_agent.py -v
```

期望：1 passed

- [ ] **Step 5: 提交**

```bash
git add backend/agents/info_collection/location/ backend/tests/test_location_agent.py
git commit -m "feat: add location agent with dynamic POI fork"
```

---

### Task 8: 信息收集子图组装

**Files:**
- Create: `backend/agents/info_collection/graph.py`

- [ ] **Step 1: 创建 graph.py**

```python
from langgraph.graph import StateGraph, END
from agents.info_collection.state import InfoCollectionState, ZoneSearchInput
from agents.info_collection.content.agent import detect_zones_node, fork_content_search, collect_content_results
from agents.info_collection.content.fork_agent import content_fork_node
from agents.info_collection.location.agent import init_location_scratchpad, fork_location_search
from agents.info_collection.location.fork_agent import location_fork_node


def build_info_collection_graph():
    graph = StateGraph(InfoCollectionState)

    # 节点
    graph.add_node("detect_zones", detect_zones_node)
    graph.add_node("content_fork", content_fork_node)       # 动态 fork 目标
    graph.add_node("init_location", init_location_scratchpad)
    graph.add_node("location_fork", location_fork_node)     # 动态 fork 目标
    graph.add_node("collect_results", collect_content_results)

    # 边
    graph.set_entry_point("detect_zones")
    graph.add_conditional_edges("detect_zones", fork_content_search, ["content_fork"])
    graph.add_edge("content_fork", "init_location")
    graph.add_conditional_edges("init_location", fork_location_search, ["location_fork"])
    graph.add_edge("location_fork", "collect_results")
    graph.add_edge("collect_results", END)

    return graph.compile()


info_collection_graph = build_info_collection_graph()
```

- [ ] **Step 2: 写集成测试**

新建 `backend/tests/test_info_collection_graph.py`：

```python
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from agents.info_collection.graph import build_info_collection_graph
from agents.info_collection.state import InfoCollectionState


def make_initial_state() -> InfoCollectionState:
    return InfoCollectionState(
        session_id="sess-graph-test",
        destination="大理",
        zones=[],
        content_results=[],
        location_results=[],
        is_complete=False,
    )


@patch("agents.info_collection.content.agent.ChatAnthropic")
@patch("agents.info_collection.content.agent.scratchpad")
@patch("agents.info_collection.content.fork_agent.search_service")
@patch("agents.info_collection.content.fork_agent.scratchpad")
@patch("agents.info_collection.location.agent.scratchpad")
@patch("agents.info_collection.location.fork_agent.amap_service")
@patch("agents.info_collection.location.fork_agent.scratchpad")
def test_graph_runs_end_to_end(
    mock_loc_sp, mock_amap, mock_loc_init_sp,
    mock_content_fork_sp, mock_search, mock_content_sp, mock_llm_class
):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='["大理古城", "洱海"]')
    mock_search.search = AsyncMock(return_value=[
        {"title": "大理攻略", "snippet": "大理古城值得一游", "link": "http://example.com"}
    ])
    mock_amap.search_poi = AsyncMock(return_value=[
        {"name": "大理古城南门", "lng": 100.158, "lat": 25.689, "type": "景点", "rating": "4.8"}
    ])

    graph = build_info_collection_graph()
    result = graph.invoke(make_initial_state())

    assert result["is_complete"] is True
    assert "大理古城" in result["zones"]
    assert "洱海" in result["zones"]
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/test_info_collection_graph.py -v
```

期望：1 passed

- [ ] **Step 4: 提交**

```bash
git add backend/agents/info_collection/graph.py backend/tests/test_info_collection_graph.py
git commit -m "feat: assemble info collection subgraph with parallel fork"
```

---

### Task 9: 集成到主 Supervisor

**Files:**
- Create: `backend/agents/supervisor/state.py`
- Create: `backend/agents/supervisor/graph.py`

- [ ] **Step 1: 创建 supervisor/state.py**

```python
from typing import TypedDict


class SupervisorState(TypedDict):
    session_id: str
    user_id: int
    requirements: dict          # 来自需求澄清 Agent
    info_collection_done: bool
    planning_done: bool
    booking_done: bool
    scratchpad_content: dict    # 各 Agent scratchpad 摘要
```

- [ ] **Step 2: 创建 supervisor/graph.py（当前只接 info_collection）**

```python
from langgraph.graph import StateGraph, END
from agents.supervisor.state import SupervisorState
from agents.info_collection.graph import info_collection_graph
from agents.info_collection.state import InfoCollectionState


def run_info_collection(state: SupervisorState) -> dict:
    req = state["requirements"]
    sub_state = InfoCollectionState(
        session_id=state["session_id"],
        destination=req.get("destination", ""),
        zones=[],
        content_results=[],
        location_results=[],
        is_complete=False,
    )
    info_collection_graph.invoke(sub_state)
    return {"info_collection_done": True}


def build_supervisor_graph():
    graph = StateGraph(SupervisorState)
    graph.add_node("info_collection", run_info_collection)
    graph.set_entry_point("info_collection")
    graph.add_edge("info_collection", END)
    return graph.compile()


supervisor_graph = build_supervisor_graph()
```

- [ ] **Step 3: 提交**

```bash
git add backend/agents/supervisor/ 
git commit -m "feat: add supervisor graph wiring info collection subgraph"
```

---

### Task 10: 全量测试验证

- [ ] **Step 1: 运行所有测试**

```bash
cd backend && pytest -v --tb=short
```

期望：全部 passed

- [ ] **Step 2: 手动冒烟测试（需真实 API key）**

```bash
cd backend && python -c "
from agents.info_collection.graph import info_collection_graph
from agents.info_collection.state import InfoCollectionState

result = info_collection_graph.invoke(InfoCollectionState(
    session_id='smoke-test',
    destination='大理',
    zones=[],
    content_results=[],
    location_results=[],
    is_complete=False,
))
print('zones:', result['zones'])
print('content_results count:', len(result['content_results']))
print('location_results count:', len(result['location_results']))
print('is_complete:', result['is_complete'])
"
```

期望：打印出片区列表、搜索结果数量，`is_complete: True`

- [ ] **Step 3: 提交**

```bash
git add -A && git commit -m "chore: plan 3 complete - info collection subgraph with dynamic fork passing"
```
