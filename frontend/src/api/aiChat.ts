import { apiFetch } from "@/api/client";
import { aiChatClientHeaders } from "@/composables/useAiChatClientKey";
import type {
  AiChatSessionConfirmResponse,
  AiChatSessionCreateResponse,
  AiChatSessionDetail,
  AiChatSessionListItem,
  AiChatSessionReplyResponse,
} from "@/types/aiChat";

export function createAiChatSession(locale: string): Promise<AiChatSessionCreateResponse> {
  const params = new URLSearchParams({ locale });
  return apiFetch<AiChatSessionCreateResponse>(`/ai-chat/sessions?${params.toString()}`, {
    method: "POST",
    headers: aiChatClientHeaders(),
  });
}

export function listAiChatSessions(clientKey: string): Promise<AiChatSessionListItem[]> {
  const params = new URLSearchParams({ client_key: clientKey });
  return apiFetch<AiChatSessionListItem[]>(`/ai-chat/sessions?${params.toString()}`, {
    headers: aiChatClientHeaders(),
  });
}

export function getAiChatSession(sessionId: string): Promise<AiChatSessionDetail> {
  return apiFetch<AiChatSessionDetail>(`/ai-chat/sessions/${sessionId}`, {
    headers: aiChatClientHeaders(),
  });
}

export function deleteAiChatSession(sessionId: string): Promise<void> {
  return apiFetch<void>(`/ai-chat/sessions/${sessionId}`, {
    method: "DELETE",
    headers: aiChatClientHeaders(),
  });
}

export function confirmAiChatSession(
  sessionId: string,
  files: File[] = [],
): Promise<AiChatSessionConfirmResponse> {
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  return apiFetch<AiChatSessionConfirmResponse>(`/ai-chat/sessions/${sessionId}/confirm`, {
    method: "POST",
    headers: aiChatClientHeaders(),
    body: formData,
  });
}

export function dismissAiChatPreview(sessionId: string): Promise<AiChatSessionDetail> {
  return apiFetch<AiChatSessionDetail>(`/ai-chat/sessions/${sessionId}/dismiss-preview`, {
    method: "POST",
    headers: aiChatClientHeaders(),
  });
}

export function replyToAiChatSession(
  sessionId: string,
  message: string,
  files: File[] = [],
): Promise<AiChatSessionReplyResponse> {
  const formData = new FormData();
  formData.set("message", message);
  for (const file of files) {
    formData.append("files", file);
  }

  return apiFetch<AiChatSessionReplyResponse>(`/ai-chat/sessions/${sessionId}/reply`, {
    method: "POST",
    headers: aiChatClientHeaders(),
    body: formData,
  });
}
