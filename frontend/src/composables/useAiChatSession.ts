import { computed, ref } from "vue";

import { formatApiError } from "@/api/client";
import { getRequest } from "@/api/requests";
import {
  confirmAiChatSession,
  createAiChatSession,
  deleteAiChatSession,
  getAiChatSession,
  listAiChatSessions,
  replyToAiChatSession,
} from "@/api/aiChat";
import type { DraftAttachment } from "@/components/intake/IntakeDraftAttachments.vue";
import { useAiChatClientKey } from "@/composables/useAiChatClientKey";
import type { AppLocale } from "@/i18n";
import type { IntakePreview, IntakeRequestDetail } from "@/types/intake";
import type { AiChatSessionListItem, ChatTurn } from "@/types/aiChat";

function toChatTurns(
  turns: Array<{
    role: "bot" | "user";
    message: string;
    step_key?: string | null;
    attachments?: import("@/types/intake").IntakeAttachment[];
  }>,
): ChatTurn[] {
  return turns.map((turn) => ({
    role: turn.role,
    message: turn.message,
    detected_language: null,
    attachments: turn.attachments ?? [],
  }));
}

function isOpenSession(status: string): boolean {
  return status === "active" || status === "pending_confirm";
}

function pickDefaultSessionId(items: AiChatSessionListItem[]): string | null {
  if (!items.length) {
    return null;
  }
  return items.find((item) => isOpenSession(item.status))?.session_id ?? items[0].session_id;
}

export function useAiChatSession(getLocale: () => AppLocale) {
  const clientKey = useAiChatClientKey();
  const sessions = ref<AiChatSessionListItem[]>([]);
  const sessionId = ref<string | null>(null);
  const turns = ref<ChatTurn[]>([]);
  const status = ref<"idle" | "active" | "pending_confirm" | "completed">("idle");
  const preview = ref<IntakePreview | null>(null);
  const result = ref<IntakeRequestDetail | null>(null);
  const loading = ref(false);
  const confirming = ref(false);
  const error = ref<string | null>(null);
  const initialized = ref(false);
  const resultModalOpen = ref(false);
  const attachments = ref<DraftAttachment[]>([]);
  const attachmentsBySession = new Map<string, DraftAttachment[]>();

  const pendingConfirm = computed(() => status.value === "pending_confirm" && preview.value !== null);
  const modalResult = computed(() => result.value ?? preview.value);

  function stashAttachments(sessionKey: string) {
    attachmentsBySession.set(sessionKey, attachments.value);
  }

  function restoreAttachments(sessionKey: string) {
    attachments.value = attachmentsBySession.get(sessionKey) ?? [];
  }

  function clearAttachments() {
    for (const item of attachments.value) {
      if (item.previewUrl) {
        URL.revokeObjectURL(item.previewUrl);
      }
    }
    attachments.value = [];
  }

  function addAttachments(files: File[]) {
    for (const file of files) {
      const isImage = file.type.startsWith("image/");
      attachments.value.push({
        id: `${file.name}-${file.size}-${file.lastModified}-${crypto.randomUUID()}`,
        file,
        previewUrl: isImage ? URL.createObjectURL(file) : null,
      });
    }
  }

  function removeAttachment(id: string) {
    attachments.value = attachments.value.filter((item) => item.id !== id);
  }

  async function refreshSessions() {
    sessions.value = await listAiChatSessions(clientKey.value);
  }

  async function loadSession(id: string) {
    if (sessionId.value) {
      stashAttachments(sessionId.value);
    }

    loading.value = true;
    error.value = null;
    try {
      const detail = await getAiChatSession(id);
      sessionId.value = detail.session_id;
      restoreAttachments(detail.session_id);
      status.value =
        detail.status === "completed"
          ? "completed"
          : detail.status === "pending_confirm"
            ? "pending_confirm"
            : "active";
      turns.value = toChatTurns(detail.turns);
      preview.value = null;
      result.value = null;
      resultModalOpen.value = false;

      if (detail.intake_request_id) {
        result.value = await getRequest(detail.intake_request_id);
      } else if (detail.status === "pending_confirm" && detail.intake_preview) {
        preview.value = detail.intake_preview;
        resultModalOpen.value = true;
      }
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      loading.value = false;
    }
  }

  async function createNew() {
    if (sessionId.value) {
      stashAttachments(sessionId.value);
    }

    loading.value = true;
    error.value = null;
    preview.value = null;
    result.value = null;
    resultModalOpen.value = false;
    clearAttachments();
    try {
      const response = await createAiChatSession(getLocale());
      sessionId.value = response.session_id;
      status.value = "active";
      turns.value = [
        {
          role: "bot",
          message: response.bot_message,
        },
      ];
      await refreshSessions();
    } catch (err) {
      status.value = "idle";
      sessionId.value = null;
      turns.value = [];
      error.value = formatApiError(err);
    } finally {
      loading.value = false;
    }
  }

  async function ensureDefaultSession() {
    if (sessionId.value) {
      return;
    }
    const nextId = pickDefaultSessionId(sessions.value);
    if (nextId) {
      await loadSession(nextId);
    }
  }

  async function activate() {
    if (!initialized.value) {
      loading.value = true;
    }
    error.value = null;
    try {
      await refreshSessions();
      initialized.value = true;
      await ensureDefaultSession();
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      loading.value = false;
    }
  }

  async function init() {
    await activate();
  }

  async function switchSession(id: string) {
    if (sessionId.value === id) {
      return;
    }
    await loadSession(id);
  }

  async function removeSession(id: string) {
    loading.value = true;
    error.value = null;
    try {
      await deleteAiChatSession(id);
      attachmentsBySession.delete(id);
      await refreshSessions();
      if (sessionId.value === id) {
        const nextId = pickDefaultSessionId(sessions.value);
        if (nextId) {
          await loadSession(nextId);
        } else {
          sessionId.value = null;
          turns.value = [];
          status.value = "idle";
          preview.value = null;
          result.value = null;
          resultModalOpen.value = false;
          clearAttachments();
        }
      }
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      loading.value = false;
    }
  }

  async function send(message: string) {
    if (!sessionId.value || loading.value || status.value === "completed" || status.value === "pending_confirm") {
      return;
    }

    const trimmed = message.trim();
    const files = attachments.value.map((item) => item.file);
    if (!trimmed && !files.length) {
      return;
    }

    loading.value = true;
    error.value = null;
    turns.value.push({
      role: "user",
      message: trimmed,
      detected_language: null,
      attachments: [],
    });

    try {
      const response = await replyToAiChatSession(sessionId.value, trimmed, files);
      const lastTurn = turns.value[turns.value.length - 1];
      if (lastTurn.role === "user") {
        if (response.user_message) {
          lastTurn.message = response.user_message;
        }
        if (response.user_attachments?.length) {
          lastTurn.attachments = response.user_attachments;
        }
      }

      clearAttachments();
      attachmentsBySession.delete(sessionId.value);

      if (response.done && response.intake_preview) {
        status.value = "pending_confirm";
        preview.value = response.intake_preview;
        resultModalOpen.value = true;
        await refreshSessions();
        return;
      }

      if (response.bot_message) {
        turns.value.push({
          role: "bot",
          message: response.bot_message,
        });
      }
      await refreshSessions();
    } catch (err) {
      turns.value = turns.value.slice(0, -1);
      error.value = formatApiError(err);
    } finally {
      loading.value = false;
    }
  }

  async function confirm() {
    if (!sessionId.value || confirming.value || status.value !== "pending_confirm") {
      return;
    }

    confirming.value = true;
    error.value = null;

    try {
      const files = attachments.value.map((item) => item.file);
      const response = await confirmAiChatSession(sessionId.value, files);
      status.value = "completed";
      result.value = response.intake_request;
      preview.value = null;
      resultModalOpen.value = false;
      attachmentsBySession.delete(sessionId.value);
      clearAttachments();

      const detail = await getAiChatSession(sessionId.value);
      turns.value = toChatTurns(detail.turns);

      await refreshSessions();
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      confirming.value = false;
    }
  }

  function dismissPreview() {
    resultModalOpen.value = false;
    if (result.value) {
      preview.value = null;
      result.value = null;
    }
  }

  function openPreviewModal() {
    if (modalResult.value) {
      resultModalOpen.value = true;
    }
  }

  return {
    sessions,
    sessionId,
    turns,
    status,
    pendingConfirm,
    preview,
    result,
    modalResult,
    resultModalOpen,
    loading,
    confirming,
    error,
    attachments,
    init,
    activate,
    createNew,
    switchSession,
    removeSession,
    send,
    confirm,
    addAttachments,
    removeAttachment,
    dismissPreview,
    openPreviewModal,
  };
}
