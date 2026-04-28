# Plan 1: 项目脚手架 + 配置管理 + 数据库 + 用户认证

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 搭建前后端项目骨架，完成配置管理、数据库表初始化、用户注册/登录 JWT 认证，所有接口可独立测试通过。

**Architecture:** FastAPI 后端 + React/Vite 前端双仓库结构，pydantic-settings 管理配置，SQLAlchemy 2.x + Alembic 管理数据库迁移，JWT 做无状态认证。

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, pydantic-settings, python-jose, passlib, React 19, Vite 6, Zustand 5, TypeScript, MySQL 8

---

## 文件结构

```
awesome-trip/
├── backend/
│   ├── .env.example
│   ├── .env                    # gitignore
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   └── versions/           # 迁移文件
│   ├── config/
│   │   └── settings.py         # pydantic-settings 统一配置
│   ├── db/
│   │   ├── base.py             # SQLAlchemy Base + engine + session
│   │   └── models/
│   │       ├── user.py         # User, UserMemory 模型
│   │       ├── trip.py         # Trip, Session, Itinerary, Booking 模型
│   │       └── memory.py       # AgentMemory, Log 模型
│   ├── api/
│   │   ├── main.py             # FastAPI app 入口
│   │   ├── deps.py             # 依赖注入（get_db, get_current_user）
│   │   └── routes/
│   │       └── auth.py         # POST /auth/register, POST /auth/login
│   ├── schemas/
│   │   └── auth.py             # Pydantic request/response schema
│   ├── services/
│   │   └── auth.py             # 注册/登录业务逻辑
│   └── tests/
│       ├── conftest.py         # pytest fixtures
│       └── test_auth.py        # 认证接口测试
└── frontend/
    ├── .env.example
    ├── .env                    # gitignore
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── src/
    │   ├── main.tsx
    │   ├── App.tsx
    │   ├── store/
    │   │   └── authStore.ts    # Zustand 用户认证状态
    │   ├── api/
    │   │   └── client.ts       # axios 实例 + 拦截器
    │   └── pages/
    │       └── LoginPage.tsx   # 登录/注册页（占位）
    └── index.html
```

---

### Task 1: 后端项目初始化

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/.env.example`
- Create: `backend/.env`

- [ ] **Step 1: 创建 backend 目录并初始化 requirements.txt**

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy==2.0.36
alembic==1.13.3
pymysql==1.1.1
pydantic-settings==2.5.2
pydantic[email]==2.9.2
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.12
pytest==8.3.3
pytest-asyncio==0.24.0
httpx==0.27.2
```

运行：
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

期望：所有包安装无报错

- [ ] **Step 2: 创建 .env.example**

```dotenv
# ── LLM ──────────────────────────────────────────
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# ── LangSmith（可选）─────────────────────────────
LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_PROJECT=awesome-trip

# ── 地图 ─────────────────────────────────────────
AMAP_API_KEY=your_amap_api_key_here
AMAP_JS_KEY=your_amap_js_key_here

# ── 内容搜索 ─────────────────────────────────────
SERPER_API_KEY=your_serper_api_key_here

# ── 旅游内容平台（可选）──────────────────────────
MAFENGWO_API_KEY=your_mafengwo_api_key_here
QIONGYOU_API_KEY=your_qiongyou_api_key_here
DIANPING_API_KEY=your_dianping_api_key_here

# ── 交通 ─────────────────────────────────────────
FLIGHTMASTER_API_KEY=your_flightmaster_api_key_here
VARIFLIGHT_API_KEY=your_variflight_api_key_here

# ── 酒店/预订 ─────────────────────────────────────
CTRIP_APP_KEY=your_ctrip_app_key_here
CTRIP_APP_SECRET=your_ctrip_app_secret_here
FLIGGY_APP_KEY=your_fliggy_app_key_here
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

- [ ] **Step 3: 创建 .env（填入本地真实值），确认 .gitignore 包含 .env**

```bash
cp .env.example .env
echo ".env" >> ../.gitignore
echo "__pycache__/" >> ../.gitignore
echo ".venv/" >> ../.gitignore
```

- [ ] **Step 4: 提交**

```bash
git add backend/requirements.txt backend/.env.example .gitignore
git commit -m "chore: init backend project structure"
```

---

### Task 2: 配置管理模块

**Files:**
- Create: `backend/config/settings.py`
- Create: `backend/config/__init__.py`

- [ ] **Step 1: 写测试**

新建 `backend/tests/test_settings.py`：

```python
def test_settings_loads():
    from config.settings import get_settings
    s = get_settings()
    assert s.db_name == "awesome_trip"
    assert s.secret_key != ""

def test_optional_keys_default_empty():
    from config.settings import get_settings
    s = get_settings()
    assert isinstance(s.mafengwo_api_key, str)
    assert isinstance(s.ctrip_app_key, str)
```

- [ ] **Step 2: 运行测试，确认失败**

```bash
cd backend && pytest tests/test_settings.py -v
```

期望：`ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: 实现 config/settings.py**

```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # LLM
    anthropic_api_key: str = ""
    # LangSmith
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "awesome-trip"
    # 地图
    amap_api_key: str = ""
    amap_js_key: str = ""
    # 搜索
    serper_api_key: str = ""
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
    db_user: str = "root"
    db_password: str = ""
    # 应用
    secret_key: str = "dev-secret-change-in-production"
    debug: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: 运行测试，确认通过**

```bash
pytest tests/test_settings.py -v
```

期望：2 passed

- [ ] **Step 5: 提交**

```bash
git add backend/config/ backend/tests/test_settings.py
git commit -m "feat: add config management with pydantic-settings"
```

---

### Task 3: 数据库连接与模型

**Files:**
- Create: `backend/db/base.py`
- Create: `backend/db/models/user.py`
- Create: `backend/db/models/trip.py`
- Create: `backend/db/models/memory.py`
- Create: `backend/db/__init__.py`
- Create: `backend/db/models/__init__.py`

- [ ] **Step 1: 创建 db/base.py**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from config.settings import get_settings

settings = get_settings()

DATABASE_URL = (
    f"mysql+pymysql://{settings.db_user}:{settings.db_password}"
    f"@{settings.db_host}:{settings.db_port}/{settings.db_name}"
    "?charset=utf8mb4"
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass
```

- [ ] **Step 2: 创建 db/models/user.py**

```python
from datetime import datetime
from sqlalchemy import BigInteger, String, Float, Text, JSON, Enum, TIMESTAMP, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    preferences: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)

    memories: Mapped[list["UserMemory"]] = relationship(back_populates="user")
    trips: Mapped[list["Trip"]] = relationship(back_populates="user")


class UserMemory(Base):
    __tablename__ = "user_memories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    source_session: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="memories")
```

- [ ] **Step 3: 创建 db/models/trip.py**

```python
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import BigInteger, String, Date, Enum, TIMESTAMP, ForeignKey, JSON, Text, INT
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    title: Mapped[str | None] = mapped_column(String(128), nullable=True)
    origin: Mapped[str | None] = mapped_column(String(64), nullable=True)
    destination: Mapped[str | None] = mapped_column(String(64), nullable=True)
    depart_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    return_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    people_count: Mapped[int | None] = mapped_column(INT, nullable=True)
    budget: Mapped[Decimal | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("planning", "confirmed", "completed"), default="planning"
    )
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="trips")
    sessions: Mapped[list["TripSession"]] = relationship(back_populates="trip")
    itineraries: Mapped[list["Itinerary"]] = relationship(back_populates="trip")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="trip")


class TripSession(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    trip_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("trips.id"), nullable=True)
    agent_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    current_node: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    trip: Mapped["Trip"] = relationship(back_populates="sessions")


class Itinerary(Base):
    __tablename__ = "itineraries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    trip_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("trips.id"), nullable=False)
    day_index: Mapped[int] = mapped_column(INT, nullable=False)
    date: Mapped[date | None] = mapped_column(Date, nullable=True)
    content: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)

    trip: Mapped["Trip"] = relationship(back_populates="itineraries")


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    trip_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("trips.id"), nullable=False)
    type: Mapped[str] = mapped_column(Enum("flight", "train", "hotel", "attraction"))
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("suggested", "confirmed", "cancelled"), default="suggested"
    )
    price: Mapped[Decimal | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)

    trip: Mapped["Trip"] = relationship(back_populates="bookings")
```

- [ ] **Step 4: 创建 db/models/memory.py**

```python
from datetime import datetime
from sqlalchemy import BigInteger, String, Text, INT, Enum, TIMESTAMP, ForeignKey, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class AgentMemory(Base):
    __tablename__ = "agent_memories"
    __table_args__ = (
        Index("idx_session_agent", "session_id", "agent_type"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False)
    agent_type: Mapped[str] = mapped_column(String(32), nullable=False)
    type: Mapped[str] = mapped_column(Enum("raw", "summary", "scratchpad_summary"))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int | None] = mapped_column(INT, nullable=True)
    covers_from: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    covers_to: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)


class Log(Base):
    __tablename__ = "logs"
    __table_args__ = (
        Index("idx_session", "session_id"),
        Index("idx_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    agent_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    level: Mapped[str] = mapped_column(Enum("info", "warning", "error"))
    event: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, default=datetime.utcnow)
```

- [ ] **Step 5: 写测试**

新建 `backend/tests/test_models.py`：

```python
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from db.base import Base
from db.models.user import User, UserMemory
from db.models.trip import Trip, TripSession, Itinerary, Booking
from db.models.memory import AgentMemory, Log


@pytest.fixture(scope="module")
def engine():
    eng = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)


@pytest.fixture
def session(engine):
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.rollback()
    s.close()


def test_create_user(session):
    user = User(username="test", email="test@example.com", password_hash="hash")
    session.add(user)
    session.flush()
    assert user.id is not None


def test_create_trip(session):
    user = User(username="trip_user", email="trip@example.com", password_hash="hash")
    session.add(user)
    session.flush()
    trip = Trip(user_id=user.id, destination="大理", status="planning")
    session.add(trip)
    session.flush()
    assert trip.id is not None


def test_create_agent_memory(session):
    mem = AgentMemory(
        session_id="sess-001",
        agent_type="clarification",
        type="raw",
        content="用户想去大理",
        token_count=10,
    )
    session.add(mem)
    session.flush()
    assert mem.id is not None
```

- [ ] **Step 6: 运行测试**

```bash
pytest tests/test_models.py -v
```

期望：3 passed

- [ ] **Step 7: 初始化 Alembic**

```bash
cd backend
alembic init alembic
```

修改 `alembic/env.py`，在 `target_metadata` 前加入：

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from db.base import Base
from db.models import user, trip, memory  # noqa: F401
target_metadata = Base.metadata
```

修改 `alembic.ini`：

```ini
sqlalchemy.url = driver://user:pass@localhost/dbname
```

改为注释掉该行，改用 env.py 动态读取（在 `env.py` 的 `run_migrations_online` 中替换 `connectable`）：

```python
from config.settings import get_settings
settings = get_settings()
configuration = config.get_section(config.config_ini_section, {})
configuration["sqlalchemy.url"] = (
    f"mysql+pymysql://{settings.db_user}:{settings.db_password}"
    f"@{settings.db_host}:{settings.db_port}/{settings.db_name}?charset=utf8mb4"
)
connectable = engine_from_config(configuration, prefix="sqlalchemy.", poolclass=pool.NullPool)
```

- [ ] **Step 8: 生成并执行迁移**

```bash
alembic revision --autogenerate -m "init tables"
alembic upgrade head
```

期望：MySQL 中出现 users / user_memories / trips / sessions / itineraries / bookings / agent_memories / logs 8 张表

- [ ] **Step 9: 提交**

```bash
git add backend/db/ backend/alembic/ backend/alembic.ini
git commit -m "feat: add database models and alembic migrations"
```

---

### Task 4: 用户认证（注册 + 登录）

**Files:**
- Create: `backend/schemas/auth.py`
- Create: `backend/services/auth.py`
- Create: `backend/api/deps.py`
- Create: `backend/api/routes/auth.py`
- Create: `backend/api/main.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_auth.py`

- [ ] **Step 1: 创建 schemas/auth.py**

```python
from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str
    email: str

    model_config = {"from_attributes": True}
```

- [ ] **Step 2: 创建 services/auth.py**

```python
from datetime import datetime, timedelta
from jose import jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from db.models.user import User
from config.settings import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 天


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expire},
        settings.secret_key,
        algorithm=ALGORITHM,
    )


def register_user(db: Session, username: str, email: str, password: str) -> User:
    if db.query(User).filter(User.email == email).first():
        raise ValueError("Email already registered")
    if db.query(User).filter(User.username == username).first():
        raise ValueError("Username already taken")
    user = User(username=username, email=email, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def login_user(db: Session, email: str, password: str) -> str:
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        raise ValueError("Invalid credentials")
    return create_access_token(user.id)
```

- [ ] **Step 3: 创建 api/deps.py**

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from db.base import SessionLocal
from db.models.user import User
from config.settings import get_settings

settings = get_settings()
bearer = HTTPBearer()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user
```

- [ ] **Step 4: 创建 api/routes/auth.py**

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from services.auth import register_user, login_user
from db.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    try:
        user = register_user(db, req.username, req.email, req.password)
        return user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    try:
        token = login_user(db, req.email, req.password)
        return TokenResponse(access_token=token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid credentials")


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user
```

- [ ] **Step 5: 创建 api/main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import auth

app = FastAPI(title="Awesome Trip API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 6: 创建 tests/conftest.py**

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db.base import Base
from api.main import app
from api.deps import get_db

TEST_DB_URL = "sqlite:///./test.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

- [ ] **Step 7: 写认证测试**

新建 `backend/tests/test_auth.py`：

```python
def test_register(client):
    resp = client.post("/api/auth/register", json={
        "username": "alice",
        "email": "alice@example.com",
        "password": "password123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert "id" in data


def test_register_duplicate_email(client):
    client.post("/api/auth/register", json={
        "username": "bob",
        "email": "bob@example.com",
        "password": "password123",
    })
    resp = client.post("/api/auth/register", json={
        "username": "bob2",
        "email": "bob@example.com",
        "password": "password456",
    })
    assert resp.status_code == 400


def test_login(client):
    client.post("/api/auth/register", json={
        "username": "carol",
        "email": "carol@example.com",
        "password": "mypassword",
    })
    resp = client.post("/api/auth/login", json={
        "email": "carol@example.com",
        "password": "mypassword",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    resp = client.post("/api/auth/login", json={
        "email": "carol@example.com",
        "password": "wrongpassword",
    })
    assert resp.status_code == 401


def test_me(client):
    client.post("/api/auth/register", json={
        "username": "dave",
        "email": "dave@example.com",
        "password": "davepass",
    })
    login = client.post("/api/auth/login", json={
        "email": "dave@example.com",
        "password": "davepass",
    })
    token = login.json()["access_token"]
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["username"] == "dave"


def test_me_no_token(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 403
```

- [ ] **Step 8: 运行测试**

```bash
pytest tests/test_auth.py -v
```

期望：6 passed

- [ ] **Step 9: 提交**

```bash
git add backend/schemas/ backend/services/ backend/api/ backend/tests/
git commit -m "feat: add user registration and JWT authentication"
```

---

### Task 5: 前端脚手架

**Files:**
- Create: `frontend/` (Vite 初始化)
- Create: `frontend/src/store/authStore.ts`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/.env.example`

- [ ] **Step 1: 初始化前端项目**

```bash
cd /path/to/awesome-trip
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install zustand axios
npm install -D @types/node
```

- [ ] **Step 2: 创建 frontend/.env.example**

```dotenv
VITE_API_BASE_URL=http://localhost:8000
VITE_AMAP_JS_KEY=your_amap_js_key_here
```

```bash
cp frontend/.env.example frontend/.env
```

- [ ] **Step 3: 创建 frontend/src/api/client.ts**

```typescript
import axios from "axios";

const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000",
  timeout: 30000,
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export default client;
```

- [ ] **Step 4: 创建 frontend/src/store/authStore.ts**

```typescript
import { create } from "zustand";
import { persist } from "zustand/middleware";
import client from "../api/client";

interface User {
  id: number;
  username: string;
  email: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  fetchMe: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,

      login: async (email, password) => {
        const { data } = await client.post("/api/auth/login", { email, password });
        localStorage.setItem("access_token", data.access_token);
        set({ token: data.access_token });
        const me = await client.get("/api/auth/me");
        set({ user: me.data });
      },

      register: async (username, email, password) => {
        await client.post("/api/auth/register", { username, email, password });
      },

      logout: () => {
        localStorage.removeItem("access_token");
        set({ user: null, token: null });
      },

      fetchMe: async () => {
        const { data } = await client.get("/api/auth/me");
        set({ user: data });
      },
    }),
    { name: "auth-storage", partialize: (state) => ({ token: state.token }) }
  )
);
```

- [ ] **Step 5: 验证前端启动**

```bash
cd frontend && npm run dev
```

期望：浏览器打开 http://localhost:5173 显示 Vite 默认页面，无报错

- [ ] **Step 6: 提交**

```bash
git add frontend/
git commit -m "feat: init frontend with Vite + React + Zustand auth store"
```

---

### Task 6: 联调验证

- [ ] **Step 1: 启动后端**

```bash
cd backend && uvicorn api.main:app --reload --port 8000
```

- [ ] **Step 2: 验证 health 接口**

```bash
curl http://localhost:8000/health
```

期望：`{"status":"ok"}`

- [ ] **Step 3: 验证注册接口**

```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","email":"test@test.com","password":"test1234"}'
```

期望：`{"id":1,"username":"testuser","email":"test@test.com"}`

- [ ] **Step 4: 验证登录接口**

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"test1234"}'
```

期望：返回 `{"access_token":"eyJ...","token_type":"bearer"}`

- [ ] **Step 5: 提交最终状态**

```bash
git add -A && git commit -m "chore: plan 1 complete - scaffold, db, auth all passing"
```
