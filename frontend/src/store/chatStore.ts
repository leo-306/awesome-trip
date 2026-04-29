import { create } from "zustand";
import client from "../api/client";

interface A2UIComponent {
  id: string;
  type: string;
  props: Record<string, unknown>;
}

interface A2UIResponse {
  version: string;
  components: A2UIComponent[];
}

interface ChatState {
  sessionId: string | null;
  a2uiComponents: A2UIComponent[];
  isComplete: boolean;
  agentStatus: string;
  formValues: Record<string, unknown>;
  createSession: () => Promise<void>;
  sendMessage: (message: string) => Promise<void>;
  handleSSEEvent: (event: { event: string; data: unknown }) => void;
  setFormValue: (field: string, value: unknown) => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  sessionId: null,
  a2uiComponents: [],
  isComplete: false,
  agentStatus: "idle",
  formValues: {},

  createSession: async () => {
    const { data } = await client.post("/api/chat/session");
    set({ sessionId: data.session_id });
  },

  sendMessage: async (message: string) => {
    const { sessionId, formValues } = get();
    if (!sessionId) return;
    set({ agentStatus: "thinking" });
    await client.post(`/api/chat/${sessionId}`, {
      message: message || JSON.stringify(formValues),
    });
    set({ agentStatus: "waiting_input" });
  },

  handleSSEEvent: (event) => {
    if (event.event === "a2ui_update" && event.data) {
      const a2ui = event.data as A2UIResponse;
      set({ a2uiComponents: a2ui.components ?? [], agentStatus: "waiting_input" });
    }
    if (event.event === "agent_status") {
      const status = (event.data as { node: string }).node;
      set({ agentStatus: status });
      if (status === "clarification_done") {
        set({ isComplete: true });
      }
    }
    if (event.event === "error") {
      set({ agentStatus: "error" });
    }
  },

  setFormValue: (field, value) => {
    set((s) => ({ formValues: { ...s.formValues, [field]: value } }));
  },
}));
