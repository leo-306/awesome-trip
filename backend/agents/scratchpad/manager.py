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
        content = self.read(session_id, agent_type)
        if "## 已收集" not in content:
            return content
        start = content.index("## 已收集")
        end = content.index("## 待收集") if "## 待收集" in content else len(content)
        return content[start:end].strip()


scratchpad = ScratchpadManager()
