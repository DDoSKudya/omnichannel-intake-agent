const STORAGE_KEY = "intake-ai-chat-client-key";
const LEGACY_STORAGE_KEY = "intake-voice-client-key";

function createClientKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `client-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function useAiChatClientKey(): { value: string } {
  if (typeof window === "undefined") {
    return { value: "server-client-key" };
  }

  const existing =
    window.localStorage.getItem(STORAGE_KEY) ?? window.localStorage.getItem(LEGACY_STORAGE_KEY);
  if (existing) {
    if (!window.localStorage.getItem(STORAGE_KEY)) {
      window.localStorage.setItem(STORAGE_KEY, existing);
    }
    return { value: existing };
  }

  const created = createClientKey();
  window.localStorage.setItem(STORAGE_KEY, created);
  return { value: created };
}

export function aiChatClientHeaders(): HeadersInit {
  return { "X-Client-Key": useAiChatClientKey().value };
}
