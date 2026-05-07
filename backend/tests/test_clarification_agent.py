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
    mock_llm.invoke.return_value = MagicMock(content="""{
        "a2ui": {
            "version": "0.9",
            "components": [
                {"id": "c1", "type": "LocationInput", "props": {"label": "出发城市", "field": "origin"}}
            ]
        },
        "requirements": {},
        "is_complete": false,
        "message": "请告诉我出发城市"
    }""")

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
    mock_llm.invoke.return_value = MagicMock(content="""{
        "a2ui": {"version": "0.9", "components": []},
        "requirements": {
            "origin": "北京", "destination": "大理",
            "depart_date": "2026-05-01", "return_date": "2026-05-07",
            "people_count": 2
        },
        "is_complete": true,
        "message": "需求已收集完毕"
    }""")

    state = make_state("北京出发，大理，5月1日到7日，2人")
    result = generate_form_node(state)

    assert result["is_complete"] is True
    assert result["requirements"]["origin"] == "北京"


@patch("agents.clarification.nodes.ChatAnthropic")
def test_messages_accumulate(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm_class.return_value = mock_llm
    mock_llm.invoke.return_value = MagicMock(content='{"a2ui":{"version":"0.9","components":[]},"requirements":{},"is_complete":false,"message":"ok"}')

    state = make_state("你好")
    result = generate_form_node(state)
    assert len(result["messages"]) == 2  # user + assistant
