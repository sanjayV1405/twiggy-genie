import { API_BASE_URL } from "./api";
import type { AgentChatResponse, ToolTraceItem } from "./types";

export interface StreamHandlers {
  onToolStarted?: (tool: { order: number; tool_name: string }) => void;
  onToolCompleted?: (trace: ToolTraceItem) => void;
  onToolFailed?: (trace: ToolTraceItem) => void;
  onChunk?: (text: string) => void;
  onFinal?: (payload: AgentChatResponse) => void;
}

/**
 * Connects to POST /api/v1/agent/chat with stream=true and dispatches real SSE events.
 */
export async function streamGenieChat(
  token: string,
  body: { message: string; conversation_id?: string | null },
  handlers: StreamHandlers,
  signal?: AbortSignal
): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/agent/chat`, {
    method: "POST",
    signal,
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      message: body.message,
      conversation_id: body.conversation_id ?? null,
      stream: true,
    }),
  });

  if (!res.ok || !res.body) {
    let msg = `Chat request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.error?.message) msg = data.error.message;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() ?? "";

    for (const block of blocks) {
      let eventName = "message";
      let dataLine = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) eventName = line.slice(6).trim();
        if (line.startsWith("data:")) dataLine += line.slice(5).trim();
      }
      if (!dataLine) continue;
      const parsed = JSON.parse(dataLine);
      if (eventName === "tool_started") handlers.onToolStarted?.(parsed);
      else if (eventName === "tool_completed") handlers.onToolCompleted?.(parsed);
      else if (eventName === "tool_failed") handlers.onToolFailed?.(parsed);
      else if (eventName === "chunk") handlers.onChunk?.(parsed.text ?? "");
      else if (eventName === "final") handlers.onFinal?.(parsed);
    }
  }
}
