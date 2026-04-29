import { useEffect, useRef } from "react";
import { useChatStore } from "../store/chatStore";

export function useSSE(sessionId: string | null) {
  const esRef = useRef<EventSource | null>(null);
  const handleSSEEvent = useChatStore((s) => s.handleSSEEvent);

  useEffect(() => {
    if (!sessionId) return;
    const token = localStorage.getItem("access_token");
    const baseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
    const url = `${baseUrl}/api/stream/${sessionId}?token=${token}`;
    const es = new EventSource(url);
    esRef.current = es;

    es.onmessage = (e) => {
      try {
        const payload = JSON.parse(e.data);
        handleSSEEvent(payload);
      } catch {
        // ignore parse error
      }
    };

    es.onerror = () => {
      es.close();
    };

    return () => {
      es.close();
    };
  }, [sessionId, handleSSEEvent]);
}
