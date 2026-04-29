import { useEffect } from "react";
import { useChatStore } from "../store/chatStore";
import { useSSE } from "../hooks/useSSE";
import { A2UIRenderer } from "../components/a2ui/A2UIRenderer";

export function PlanningPage() {
  const sessionId = useChatStore((s) => s.sessionId);
  const a2uiComponents = useChatStore((s) => s.a2uiComponents);
  const agentStatus = useChatStore((s) => s.agentStatus);
  const isComplete = useChatStore((s) => s.isComplete);
  const createSession = useChatStore((s) => s.createSession);
  const sendMessage = useChatStore((s) => s.sendMessage);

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
        <p>需求收集完毕，正在规划行程...</p>
      ) : (
        <A2UIRenderer components={a2uiComponents} onSubmit={handleSubmit} />
      )}
    </div>
  );
}
