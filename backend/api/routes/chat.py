import asyncio
import json
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from api.deps import get_db, get_current_user
from db.models.user import User
from schemas.chat import ChatRequest
from services.session import create_session, get_session, get_user_memories
from agents.clarification.graph import clarification_graph
from agents.clarification.state import ClarificationState
from agents.user_memory.agent import run_user_memory_agent

router = APIRouter(tags=["chat"])

# 内存队列：session_id -> asyncio.Queue
_sse_queues: dict = {}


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
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = get_session(db, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    queue = get_or_create_queue(session_id)

    async def event_generator():
        yield 'data: {"event": "connected"}\n\n'
        while True:
            if await request.is_disconnected():
                break
            try:
                event = await asyncio.wait_for(queue.get(), timeout=1.0)
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                if event.get("event") == "done":
                    break
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"
            except asyncio.CancelledError:
                break

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat/{session_id}")
async def chat(
    session_id: str,
    req: ChatRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = get_session(db, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    queue = get_or_create_queue(session_id)
    memories = get_user_memories(db, current_user.id)

    agent_state = session.agent_state or {}
    state = ClarificationState(
        session_id=session_id,
        user_id=current_user.id,
        user_message=req.message,
        user_memories=memories,
        requirements=agent_state.get("requirements", {}),
        a2ui_response=None,
        is_complete=False,
        messages=agent_state.get("messages", []),
    )

    result = clarification_graph.invoke(state)

    # 更新 session 状态
    session.agent_state = {
        "requirements": result["requirements"],
        "messages": result["messages"],
        "is_complete": result["is_complete"],
    }
    db.commit()

    # 推送 A2UI 事件
    await queue.put({
        "event": "a2ui_update",
        "data": result["a2ui_response"],
    })

    if result["is_complete"]:
        await queue.put({"event": "agent_status", "data": {"node": "clarification_done"}})

    background_tasks.add_task(
        run_user_memory_agent,
        db=db,
        user_id=current_user.id,
        session_id=session_id,
        conversation=f"用户：{req.message}",
    )

    return {"status": "ok", "is_complete": result["is_complete"]}
