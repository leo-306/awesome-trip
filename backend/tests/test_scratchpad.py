import pytest
import os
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
