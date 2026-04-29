from pydantic import BaseModel
from typing import Any


class ChatRequest(BaseModel):
    message: str


class SSEEvent(BaseModel):
    event: str   # a2ui_update | agent_status | itinerary | error
    data: Any
