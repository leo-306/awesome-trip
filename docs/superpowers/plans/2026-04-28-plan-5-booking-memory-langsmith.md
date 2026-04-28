# Plan 5: 预订子图 + 用户记忆总结 Agent + LangSmith

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现航班/火车/酒店预订子图（早期搜索聚合 + 跳转链接）、异步用户记忆总结 Agent（BackgroundTasks）、LangSmith tracing 接入，完成全链路端到端跑通。

**Architecture:** 预订子图三个 Agent 并行运行，结果写入 bookings 表并通过 SSE 推送前端；用户记忆 Agent 每次请求后异步执行，提炼偏好写入 user_memories 表；LangSmith 通过环境变量零侵入接入 LangGraph tracing。

**Tech Stack:** LangGraph Send API, langchain-anthropic, httpx, FastAPI BackgroundTasks, LangSmith

**前置条件:** Plan 4 全部完成（行程规划/编辑 Agent 可运行，itineraries 表有数据）

---

## 文件结构

```
backend/
  agents/
    booking/
      __init__.py
      state.py                  # BookingState
      flight/
        __init__.py
        agent.py                # 航班 Agent（搜索聚合 + 跳转链接）
      train/
        __init__.py
        agent.py                # 火车 Agent（12306-MCP 查询）
      hotel/
        __init__.py
        agent.py                # 酒店 Agent（携程/飞猪搜索）
      graph.py                  # 预订子图（三者并行）
    user_memory/
      __init__.py
      agent.py                  # 用户记忆总结 Agent
  services/
    booking_store.py            # bookings 表读写
  api/routes/
    booking.py                  # GET /api/trips/{trip_id}/bookings
  tests/
    test_flight_agent.py
    test_train_agent.py
    test_hotel_agent.py
    test_booking_graph.py
    test_user_memory_agent.py
    test_booking_api.py
```

---

### Task 1: 预订持久化服务

**Files:**
- Create: `backend/services/booking_store.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_booking_store.py`：

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User
from db.models.trip import Trip, Booking
from services.booking_store import BookingStore


@pytest.fixture(scope="module")
def db_with_trip():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    user = User(username="bk_user", email="bk@test.com", password_hash="h")
    db.add(user)
    db.commit()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    db.add(trip)
    db.commit()
    yield db, trip.id
    db.close()


def test_save_flight(db_with_trip):
    db, trip_id = db_with_trip
    store = BookingStore(db)
    booking = store.save(
        trip_id=trip_id,
        booking_type="flight",
        provider="去哪儿",
        detail={"flight_no": "CA1234", "depart": "北京", "arrive": "大理", "price": 980},
        price=980.0,
    )
    assert booking.id is not None
    assert booking.type == "flight"
    assert booking.status == "suggested"


def test_get_bookings(db_with_trip):
    db, trip_id = db_with_trip
    store = BookingStore(db)
    store.save(trip_id, "hotel", "携程", {"hotel_name": "大理古城客栈"}, 380.0)
    bookings = store.get_all(trip_id)
    assert len(bookings) >= 1


def test_confirm_booking(db_with_trip):
    db, trip_id = db_with_trip
    store = BookingStore(db)
    b = store.save(trip_id, "train", "12306", {"train_no": "G88"}, 320.0)
    confirmed = store.confirm(b.id)
    assert confirmed.status == "confirmed"
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_booking_store.py -v
```

- [ ] **Step 3: 实现 services/booking_store.py**

```python
from sqlalchemy.orm import Session
from db.models.trip import Booking


class BookingStore:
    def __init__(self, db: Session):
        self.db = db

    def save(
        self,
        trip_id: int,
        booking_type: str,
        provider: str,
        detail: dict,
        price: float | None = None,
        external_id: str | None = None,
    ) -> Booking:
        booking = Booking(
            trip_id=trip_id,
            type=booking_type,
            provider=provider,
            detail=detail,
            price=price,
            external_id=external_id,
            status="suggested",
        )
        self.db.add(booking)
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def get_all(self, trip_id: int) -> list[Booking]:
        return (
            self.db.query(Booking)
            .filter(Booking.trip_id == trip_id)
            .order_by(Booking.created_at)
            .all()
        )

    def confirm(self, booking_id: int) -> Booking:
        b = self.db.query(Booking).filter(Booking.id == booking_id).first()
        if not b:
            raise ValueError(f"Booking {booking_id} not found")
        b.status = "confirmed"
        self.db.commit()
        self.db.refresh(b)
        return b
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_booking_store.py -v
```

期望：3 passed

- [ ] **Step 5: 提交**

```bash
git add backend/services/booking_store.py backend/tests/test_booking_store.py
git commit -m "feat: add booking persistence service"
```

---

### Task 2: 航班 Agent

**Files:**
- Create: `backend/agents/booking/state.py`
- Create: `backend/agents/booking/flight/agent.py`

- [ ] **Step 1: 创建 booking/state.py**

```python
from typing import TypedDict, Annotated
import operator


class BookingResult(TypedDict):
    type: str           # flight | train | hotel
    provider: str
    detail: dict
    price: float | None
    booking_url: str    # 跳转购票链接


class BookingState(TypedDict):
    session_id: str
    trip_id: int
    requirements: dict
    flight_results: Annotated[list[BookingResult], operator.add]
    train_results: Annotated[list[BookingResult], operator.add]
    hotel_results: Annotated[list[BookingResult], operator.add]
    is_complete: bool
```

- [ ] **Step 2: 写测试**

新建 `backend/tests/test_flight_agent.py`：

```python
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from agents.booking.flight.agent import search_flights
from agents.booking.state import BookingState


def make_state() -> BookingState:
    return BookingState(
        session_id="sess-flight",
        trip_id=1,
        requirements={
            "origin": "北京", "destination": "大理",
            "depart_date": "2026-05-01", "return_date": "2026-05-07",
            "people_count": 2,
        },
        flight_results=[],
        train_results=[],
        hotel_results=[],
        is_complete=False,
    )


@patch("agents.booking.flight.agent.SearchService")
def test_search_flights_returns_results(mock_search_class):
    mock_search = MagicMock()
    mock_search_class.return_value = mock_search
    mock_search.search = AsyncMock(return_value=[
        {"title": "北京-大理 机票 ¥980 起", "snippet": "CA1234 08:00-12:30", "link": "http://qunar.com/flight/1"},
        {"title": "MU5678 北京大兴-大理", "snippet": "¥1080 经济舱", "link": "http://ctrip.com/flight/2"},
    ])

    result = search_flights(make_state())

    assert len(result["flight_results"]) >= 1
    assert result["flight_results"][0]["type"] == "flight"
    assert "booking_url" in result["flight_results"][0]


@patch("agents.booking.flight.agent.SearchService")
def test_search_flights_empty_key_returns_placeholder(mock_search_class):
    mock_search = MagicMock()
    mock_search_class.return_value = mock_search
    mock_search.search = AsyncMock(return_value=[])

    result = search_flights(make_state())
    # 无结果时返回兜底跳转链接
    assert len(result["flight_results"]) >= 1
    assert "qunar.com" in result["flight_results"][0]["booking_url"] or \
           "ctrip.com" in result["flight_results"][0]["booking_url"]
```

- [ ] **Step 3: 实现 flight/agent.py**

```python
import asyncio
import urllib.parse
from agents.booking.state import BookingState, BookingResult
from services.search import SearchService

search_service = SearchService()


def search_flights(state: BookingState) -> dict:
    req = state["requirements"]
    origin = req.get("origin", "")
    destination = req.get("destination", "")
    depart_date = req.get("depart_date", "")

    query = f"{origin} {destination} 机票 {depart_date} 特价"
    results = asyncio.get_event_loop().run_until_complete(
        search_service.search(query, num=5)
    )

    flight_results: list[BookingResult] = []

    for r in results[:3]:
        flight_results.append(BookingResult(
            type="flight",
            provider="搜索聚合",
            detail={"title": r["title"], "snippet": r["snippet"]},
            price=None,
            booking_url=r["link"],
        ))

    # 兜底：无结果时给去哪儿/携程搜索链接
    if not flight_results:
        encoded = urllib.parse.quote(f"{origin}-{destination}")
        flight_results.append(BookingResult(
            type="flight",
            provider="去哪儿",
            detail={"note": "请前往去哪儿搜索航班"},
            price=None,
            booking_url=f"https://www.qunar.com/site/flightSearch.htm#fromCity={urllib.parse.quote(origin)}&toCity={urllib.parse.quote(destination)}&fromDate={depart_date}",
        ))

    return {"flight_results": flight_results}
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_flight_agent.py -v
```

期望：2 passed

- [ ] **Step 5: 提交**

```bash
git add backend/agents/booking/ backend/tests/test_flight_agent.py
git commit -m "feat: add flight booking agent with search aggregation"
```

---

### Task 3: 火车 Agent

**Files:**
- Create: `backend/agents/booking/train/agent.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_train_agent.py`：

```python
from unittest.mock import patch, AsyncMock, MagicMock
from agents.booking.train.agent import search_trains
from agents.booking.state import BookingState


def make_state() -> BookingState:
    return BookingState(
        session_id="sess-train", trip_id=1,
        requirements={"origin": "北京", "destination": "大理", "depart_date": "2026-05-01"},
        flight_results=[], train_results=[], hotel_results=[], is_complete=False,
    )


@patch("agents.booking.train.agent.SearchService")
def test_search_trains_returns_results(mock_search_class):
    mock_search = MagicMock()
    mock_search_class.return_value = mock_search
    mock_search.search = AsyncMock(return_value=[
        {"title": "北京到大理高铁 G88 时刻表", "snippet": "G88 08:00出发 约22小时", "link": "http://12306.cn/1"},
    ])

    result = search_trains(make_state())
    assert len(result["train_results"]) >= 1
    assert result["train_results"][0]["type"] == "train"


@patch("agents.booking.train.agent.SearchService")
def test_search_trains_provides_12306_fallback(mock_search_class):
    mock_search = MagicMock()
    mock_search_class.return_value = mock_search
    mock_search.search = AsyncMock(return_value=[])

    result = search_trains(make_state())
    assert any("12306" in r["booking_url"] for r in result["train_results"])
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_train_agent.py -v
```

- [ ] **Step 3: 实现 train/agent.py**

```python
import asyncio
import urllib.parse
from agents.booking.state import BookingState, BookingResult
from services.search import SearchService

search_service = SearchService()


def search_trains(state: BookingState) -> dict:
    req = state["requirements"]
    origin = req.get("origin", "")
    destination = req.get("destination", "")
    depart_date = req.get("depart_date", "")

    query = f"{origin} {destination} 高铁 火车 {depart_date} 时刻表 余票"
    results = asyncio.get_event_loop().run_until_complete(
        search_service.search(query, num=5)
    )

    train_results: list[BookingResult] = []

    for r in results[:3]:
        train_results.append(BookingResult(
            type="train",
            provider="12306",
            detail={"title": r["title"], "snippet": r["snippet"]},
            price=None,
            booking_url=r["link"] if "12306" in r["link"] else "https://www.12306.cn",
        ))

    if not train_results:
        train_results.append(BookingResult(
            type="train",
            provider="12306",
            detail={"note": "请前往 12306 查询火车票"},
            price=None,
            booking_url=(
                f"https://www.12306.cn/index/pages/tickets/tickets.html"
                f"?fs={urllib.parse.quote(origin)}&ts={urllib.parse.quote(destination)}&date={depart_date}"
            ),
        ))

    return {"train_results": train_results}
```

- [ ] **Step 4: 运行测试**

```bash
pytest tests/test_train_agent.py -v
```

期望：2 passed

- [ ] **Step 5: 提交**

```bash
git add backend/agents/booking/train/ backend/tests/test_train_agent.py
git commit -m "feat: add train booking agent with 12306 fallback"
```

---

### Task 4: 酒店 Agent

**Files:**
- Create: `backend/agents/booking/hotel/agent.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_hotel_agent.py`：

```python
from unittest.mock import patch, AsyncMock, MagicMock
from agents.booking.hotel.agent import search_hotels
from agents.booking.state import BookingState


def make_state() -> BookingState:
    return BookingState(
        session_id="sess-hotel", trip_id=1,
        requirements={
            "destination": "大理", "depart_date": "2026-05-01",
            "return_date": "2026-05-07", "people_count": 2, "budget": 5000,
        },
        flight_results=[], train_results=[], hotel_results=[], is_complete=False,
    )


@patch("agents.booking.hotel.agent.SearchService")
def test_search_hotels_returns_results(mock_search_class):
    mock_search = MagicMock()
    mock_search_class.return_value = mock_search
    mock_search.search = AsyncMock(return_value=[
        {"title": "大理古城客栈 ¥380/晚", "snippet": "古城核心位置，评分4.8", "link": "http://ctrip.com/hotel/1"},
        {"title": "洱海边精品民宿 ¥580/晚", "snippet": "无边泳池，洱海景观", "link": "http://fliggy.com/hotel/2"},
    ])

    result = search_hotels(make_state())
    assert len(result["hotel_results"]) >= 1
    assert result["hotel_results"][0]["type"] == "hotel"


@patch("agents.booking.hotel.agent.SearchService")
def test_search_hotels_provides_ctrip_fallback(mock_search_class):
    mock_search = MagicMock()
    mock_search_class.return_value = mock_search
    mock_search.search = AsyncMock(return_value=[])

    result = search_hotels(make_state())
    assert any("ctrip.com" in r["booking_url"] or "fliggy.com" in r["booking_url"]
               for r in result["hotel_results"])
```

- [ ] **Step 2: 实现 hotel/agent.py**

```python
import asyncio
import urllib.parse
from agents.booking.state import BookingState, BookingResult
from services.search import SearchService

search_service = SearchService()


def search_hotels(state: BookingState) -> dict:
    req = state["requirements"]
    destination = req.get("destination", "")
    depart_date = req.get("depart_date", "")
    return_date = req.get("return_date", "")
    budget = req.get("budget", "")

    query = f"{destination} 酒店 民宿 推荐 {depart_date} 预算{budget}"
    results = asyncio.get_event_loop().run_until_complete(
        search_service.search(query, num=6)
    )

    hotel_results: list[BookingResult] = []

    for r in results[:4]:
        hotel_results.append(BookingResult(
            type="hotel",
            provider="搜索聚合",
            detail={"title": r["title"], "snippet": r["snippet"]},
            price=None,
            booking_url=r["link"],
        ))

    if not hotel_results:
        encoded_dest = urllib.parse.quote(destination)
        hotel_results.append(BookingResult(
            type="hotel",
            provider="携程",
            detail={"note": "请前往携程搜索酒店"},
            price=None,
            booking_url=f"https://hotels.ctrip.com/domestic/listing.html?city={encoded_dest}&checkin={depart_date}&checkout={return_date}",
        ))

    return {"hotel_results": hotel_results}
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/test_hotel_agent.py -v
```

期望：2 passed

- [ ] **Step 4: 提交**

```bash
git add backend/agents/booking/hotel/ backend/tests/test_hotel_agent.py
git commit -m "feat: add hotel booking agent with Ctrip fallback"
```

---

### Task 5: 预订子图组装

**Files:**
- Create: `backend/agents/booking/graph.py`

- [ ] **Step 1: 创建 graph.py**

```python
from langgraph.graph import StateGraph, END
from langgraph.types import Send
from agents.booking.state import BookingState
from agents.booking.flight.agent import search_flights
from agents.booking.train.agent import search_trains
from agents.booking.hotel.agent import search_hotels


def fork_booking_search(state: BookingState) -> list[Send]:
    """并行触发三个预订 Agent"""
    return [
        Send("search_flights", state),
        Send("search_trains", state),
        Send("search_hotels", state),
    ]


def collect_booking_results(state: BookingState) -> dict:
    return {"is_complete": True}


def build_booking_graph():
    graph = StateGraph(BookingState)
    graph.add_node("search_flights", search_flights)
    graph.add_node("search_trains", search_trains)
    graph.add_node("search_hotels", search_hotels)
    graph.add_node("collect_results", collect_booking_results)

    graph.set_entry_point("fork_booking")
    graph.add_node("fork_booking", lambda s: {})
    graph.add_conditional_edges("fork_booking", fork_booking_search,
                                 ["search_flights", "search_trains", "search_hotels"])
    graph.add_edge("search_flights", "collect_results")
    graph.add_edge("search_trains", "collect_results")
    graph.add_edge("search_hotels", "collect_results")
    graph.add_edge("collect_results", END)

    return graph.compile()


booking_graph = build_booking_graph()
```

- [ ] **Step 2: 写集成测试**

新建 `backend/tests/test_booking_graph.py`：

```python
from unittest.mock import patch, AsyncMock, MagicMock
from agents.booking.graph import build_booking_graph
from agents.booking.state import BookingState


def make_state() -> BookingState:
    return BookingState(
        session_id="sess-booking-graph", trip_id=1,
        requirements={"origin": "北京", "destination": "大理",
                       "depart_date": "2026-05-01", "return_date": "2026-05-07", "people_count": 2},
        flight_results=[], train_results=[], hotel_results=[], is_complete=False,
    )


@patch("agents.booking.flight.agent.search_service")
@patch("agents.booking.train.agent.search_service")
@patch("agents.booking.hotel.agent.search_service")
def test_booking_graph_runs_all_agents(mock_hotel, mock_train, mock_flight):
    mock_flight.search = AsyncMock(return_value=[
        {"title": "CA1234", "snippet": "北京-大理", "link": "http://qunar.com/1"}
    ])
    mock_train.search = AsyncMock(return_value=[
        {"title": "G88 高铁", "snippet": "北京-大理", "link": "http://12306.cn/1"}
    ])
    mock_hotel.search = AsyncMock(return_value=[
        {"title": "大理古城客栈", "snippet": "¥380/晚", "link": "http://ctrip.com/1"}
    ])

    graph = build_booking_graph()
    result = graph.invoke(make_state())

    assert result["is_complete"] is True
    assert len(result["flight_results"]) >= 1
    assert len(result["train_results"]) >= 1
    assert len(result["hotel_results"]) >= 1
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/test_booking_graph.py -v
```

期望：1 passed

- [ ] **Step 4: 提交**

```bash
git add backend/agents/booking/graph.py backend/tests/test_booking_graph.py
git commit -m "feat: assemble booking subgraph with parallel flight/train/hotel agents"
```

---

### Task 6: 预订 API

**Files:**
- Create: `backend/api/routes/booking.py`
- Modify: `backend/api/main.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_booking_api.py`：

```python
from tests.conftest import *  # noqa
from db.models.user import User
from db.models.trip import Trip, Booking


def setup_trip_booking(client, db):
    client.post("/api/auth/register", json={
        "username": "bk_api_user", "email": "bk_api@test.com", "password": "pass1234"
    })
    login = client.post("/api/auth/login", json={"email": "bk_api@test.com", "password": "pass1234"})
    token = login.json()["access_token"]
    user = db.query(User).filter(User.email == "bk_api@test.com").first()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    db.add(trip)
    db.commit()
    b = Booking(trip_id=trip.id, type="flight", provider="去哪儿",
                detail={"title": "CA1234"}, status="suggested", price=980)
    db.add(b)
    db.commit()
    return token, trip.id, b.id


def test_get_bookings(client, db):
    token, trip_id, _ = setup_trip_booking(client, db)
    resp = client.get(f"/api/trips/{trip_id}/bookings",
                      headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert data[0]["type"] == "flight"


def test_confirm_booking(client, db):
    token, trip_id, booking_id = setup_trip_booking(client, db)
    resp = client.patch(
        f"/api/bookings/{booking_id}/confirm",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "confirmed"
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_booking_api.py -v
```

- [ ] **Step 3: 创建 api/routes/booking.py**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from db.models.user import User
from db.models.trip import Trip, Booking
from services.booking_store import BookingStore

router = APIRouter(tags=["booking"])


@router.get("/trips/{trip_id}/bookings")
def get_bookings(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    trip = db.query(Trip).filter(Trip.id == trip_id, Trip.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    store = BookingStore(db)
    bookings = store.get_all(trip_id)
    return [
        {
            "id": b.id, "type": b.type, "provider": b.provider,
            "detail": b.detail, "status": b.status,
            "price": float(b.price) if b.price else None,
        }
        for b in bookings
    ]


@router.patch("/bookings/{booking_id}/confirm")
def confirm_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    trip = db.query(Trip).filter(
        Trip.id == booking.trip_id, Trip.user_id == current_user.id
    ).first()
    if not trip:
        raise HTTPException(status_code=403, detail="Not your booking")
    store = BookingStore(db)
    confirmed = store.confirm(booking_id)
    return {"id": confirmed.id, "status": confirmed.status}
```

- [ ] **Step 4: 注册路由**

在 `backend/api/main.py` 追加：

```python
from api.routes import auth, chat, itinerary, booking  # 修改 import

app.include_router(booking.router, prefix="/api")  # 新增
```

- [ ] **Step 5: 运行测试**

```bash
pytest tests/test_booking_api.py -v
```

期望：2 passed

- [ ] **Step 6: 提交**

```bash
git add backend/api/routes/booking.py backend/api/main.py backend/tests/test_booking_api.py
git commit -m "feat: add booking REST API with confirm endpoint"
```

---

### Task 7: 用户记忆总结 Agent

**Files:**
- Create: `backend/agents/user_memory/agent.py`
- Modify: `backend/api/routes/chat.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_user_memory_agent.py`：

```python
import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User, UserMemory
from agents.user_memory.agent import run_user_memory_agent


@pytest.fixture(scope="module")
def db_with_user():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    user = User(username="mem_user", email="mem@test.com", password_hash="h")
    db.add(user)
    db.commit()
    yield db, user.id
    db.close()


@patch("agents.user_memory.agent.ChatAnthropic")
def test_agent_saves_memories(mock_llm_class, db_with_user):
    db, user_id = db_with_user
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='''[
        {"category": "preference", "content": "偏好靠窗座位", "confidence": 0.9},
        {"category": "restriction", "content": "不吃辣", "confidence": 1.0}
    ]''')

    run_user_memory_agent(
        db=db,
        user_id=user_id,
        session_id="sess-mem",
        conversation="用户说：我要靠窗的座位，另外我不吃辣",
    )

    memories = db.query(UserMemory).filter(UserMemory.user_id == user_id).all()
    assert len(memories) >= 2
    contents = [m.content for m in memories]
    assert any("靠窗" in c for c in contents)


@patch("agents.user_memory.agent.ChatAnthropic")
def test_agent_handles_invalid_json(mock_llm_class, db_with_user):
    db, user_id = db_with_user
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content="无法解析的内容")

    # 不应抛异常
    run_user_memory_agent(db=db, user_id=user_id, session_id="sess-mem-2", conversation="测试")
```

- [ ] **Step 2: 运行，确认失败**

```bash
pytest tests/test_user_memory_agent.py -v
```

- [ ] **Step 3: 实现 agents/user_memory/agent.py**

```python
import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from sqlalchemy.orm import Session
from db.models.user import UserMemory
from config.settings import get_settings

settings = get_settings()

MEMORY_PROMPT = """你是用户偏好分析助手。分析以下对话，提炼用户的旅行偏好、习惯和禁忌。

对话内容：
{conversation}

已有记忆（避免重复）：
{existing_memories}

请输出 JSON 数组，每项包含 category（preference/habit/restriction/interest）、content、confidence（0-1）：
[
  {{"category": "preference", "content": "偏好靠窗座位", "confidence": 0.9}}
]

如果没有新信息，输出空数组 []。只输出 JSON，不要其他内容。"""


def run_user_memory_agent(db: Session, user_id: int, session_id: str, conversation: str) -> None:
    """异步运行，不抛异常，失败静默处理"""
    try:
        existing = db.query(UserMemory).filter(UserMemory.user_id == user_id).all()
        existing_str = "\n".join(f"[{m.category}] {m.content}" for m in existing) or "暂无"

        llm = ChatAnthropic(
            model="claude-haiku-4-5",
            api_key=settings.anthropic_api_key,
            max_tokens=1024,
        )

        prompt = MEMORY_PROMPT.format(conversation=conversation, existing_memories=existing_str)
        response = llm.invoke([HumanMessage(content=prompt)])

        try:
            memories = json.loads(response.content)
        except json.JSONDecodeError:
            return

        for item in memories:
            if not isinstance(item, dict) or not item.get("content"):
                continue
            existing_contents = [m.content for m in existing]
            if item["content"] in existing_contents:
                continue
            mem = UserMemory(
                user_id=user_id,
                category=item.get("category", "preference"),
                content=item["content"],
                confidence=float(item.get("confidence", 1.0)),
                source_session=session_id,
            )
            db.add(mem)

        db.commit()

    except Exception:
        pass  # 异步后台任务，静默失败不影响主流程
```

- [ ] **Step 4: 在 chat.py 中接入 BackgroundTasks**

在 `backend/api/routes/chat.py` 的 `chat` 接口中追加 BackgroundTask：

```python
from fastapi import BackgroundTasks
from agents.user_memory.agent import run_user_memory_agent

@router.post("/chat/{session_id}")
async def chat(
    session_id: str,
    req: ChatRequest,
    background_tasks: BackgroundTasks,          # 新增
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # ... 原有逻辑不变 ...

    # 异步触发用户记忆总结（在 clarification graph invoke 之后添加）
    conversation = f"用户：{req.message}"
    background_tasks.add_task(
        run_user_memory_agent,
        db=db,
        user_id=current_user.id,
        session_id=session_id,
        conversation=conversation,
    )

    return {"status": "ok", "is_complete": result["is_complete"]}
```

- [ ] **Step 5: 运行测试**

```bash
pytest tests/test_user_memory_agent.py -v
```

期望：2 passed

- [ ] **Step 6: 提交**

```bash
git add backend/agents/user_memory/ backend/api/routes/chat.py backend/tests/test_user_memory_agent.py
git commit -m "feat: add async user memory summarization agent"
```

---

### Task 8: LangSmith Tracing 接入

**Files:**
- Modify: `backend/api/main.py`

- [ ] **Step 1: 在 main.py 启动时配置 LangSmith**

在 `backend/api/main.py` 顶部追加（所有 import 之后）：

```python
import os
from config.settings import get_settings

settings = get_settings()

# LangSmith tracing（可选，env 未配置时自动跳过）
if settings.langchain_tracing_v2 and settings.langchain_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project
```

- [ ] **Step 2: 验证 tracing 开关**

在 `.env` 中设置：

```dotenv
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_real_langsmith_key
```

启动后端，触发一次 chat 请求，登录 https://smith.langchain.com 查看 trace 是否出现。

若 key 为空，程序正常运行，不报错。

- [ ] **Step 3: 提交**

```bash
git add backend/api/main.py
git commit -m "feat: add LangSmith tracing with optional env-based activation"
```

---

### Task 9: Supervisor 接入完整子图

**Files:**
- Modify: `backend/agents/supervisor/graph.py`

- [ ] **Step 1: 更新 supervisor/graph.py 接入全部子图**

```python
from langgraph.graph import StateGraph, END
from agents.supervisor.state import SupervisorState
from agents.info_collection.graph import info_collection_graph
from agents.info_collection.state import InfoCollectionState
from agents.itinerary.graph import itinerary_graph
from agents.itinerary.state import ItineraryState
from agents.booking.graph import booking_graph
from agents.booking.state import BookingState
from agents.scratchpad.manager import scratchpad
from services.itinerary_store import ItineraryStore
from services.booking_store import BookingStore


def run_info_collection(state: SupervisorState) -> dict:
    req = state["requirements"]
    sub_state = InfoCollectionState(
        session_id=state["session_id"],
        destination=req.get("destination", ""),
        zones=[], content_results=[], location_results=[], is_complete=False,
    )
    info_collection_graph.invoke(sub_state)
    return {"info_collection_done": True}


def run_itinerary_planning(state: SupervisorState) -> dict:
    from services.session import get_user_memories
    # 注意：此处 db 从 state 传入，Supervisor 需要携带 db 引用
    # 简化：直接读 scratchpad 摘要，user_memories 从 state 获取
    req = state["requirements"]
    sub_state = ItineraryState(
        session_id=state["session_id"],
        trip_id=state.get("trip_id", 0),
        requirements=req,
        content_summary="",
        location_summary="",
        user_memories=state.get("user_memories", []),
        itinerary_days=[],
        is_complete=False,
    )
    result = itinerary_graph.invoke(sub_state)
    return {"planning_done": True, "scratchpad_content": {"itinerary_days": result["itinerary_days"]}}


def run_booking(state: SupervisorState) -> dict:
    req = state["requirements"]
    sub_state = BookingState(
        session_id=state["session_id"],
        trip_id=state.get("trip_id", 0),
        requirements=req,
        flight_results=[], train_results=[], hotel_results=[], is_complete=False,
    )
    booking_graph.invoke(sub_state)
    return {"booking_done": True}


def build_supervisor_graph():
    graph = StateGraph(SupervisorState)
    graph.add_node("info_collection", run_info_collection)
    graph.add_node("itinerary_planning", run_itinerary_planning)
    graph.add_node("booking", run_booking)

    graph.set_entry_point("info_collection")
    graph.add_edge("info_collection", "itinerary_planning")
    graph.add_edge("itinerary_planning", "booking")
    graph.add_edge("booking", END)

    return graph.compile()


supervisor_graph = build_supervisor_graph()
```

- [ ] **Step 2: 提交**

```bash
git add backend/agents/supervisor/graph.py
git commit -m "feat: wire full supervisor graph - info collection -> planning -> booking"
```

---

### Task 10: 全链路端到端测试

- [ ] **Step 1: 运行全量后端测试**

```bash
cd backend && pytest -v --tb=short
```

期望：全部 passed，无 failed

- [ ] **Step 2: 端到端冒烟测试（需真实 API key）**

```bash
cd backend && python -c "
from agents.supervisor.graph import supervisor_graph
from agents.supervisor.state import SupervisorState

result = supervisor_graph.invoke(SupervisorState(
    session_id='e2e-smoke',
    user_id=1,
    trip_id=1,
    requirements={
        'origin': '北京', 'destination': '大理',
        'depart_date': '2026-05-01', 'return_date': '2026-05-05',
        'people_count': 2, 'budget': 8000,
    },
    info_collection_done=False,
    planning_done=False,
    booking_done=False,
    scratchpad_content={},
    user_memories=[],
))
print('info_collection_done:', result['info_collection_done'])
print('planning_done:', result['planning_done'])
print('booking_done:', result['booking_done'])
"
```

期望：三个 done 均为 True，无报错

- [ ] **Step 3: 启动前后端联调**

```bash
# 终端1
cd backend && uvicorn api.main:app --reload --port 8000

# 终端2
cd frontend && npm run dev
```

完整用户流程：
1. 打开 http://localhost:5173
2. 自动触发需求澄清表单（A2UI 渲染）
3. 填写目的地/日期/人数/预算
4. 提交后 SSE 推送行程数据
5. 切换天数查看地图路线（Marker + Polyline）
6. 查看航班/火车/酒店建议（含跳转链接）

- [ ] **Step 4: 最终提交**

```bash
git add -A && git commit -m "chore: plan 5 complete - full pipeline booking + user memory + LangSmith passing"
```
