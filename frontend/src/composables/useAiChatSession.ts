import { computed, reactive, ref } from "vue";

import { formatApiError } from "@/api/client";
import { getRequest } from "@/api/requests";
import {
  confirmAiChatSession,
  createAiChatSession,
  deleteAiChatSession,
  dismissAiChatPreview,
  getAiChatSession,
  listAiChatSessions,
  replyToAiChatSession,
} from "@/api/aiChat";
import type { DraftAttachment } from "@/components/intake/IntakeDraftAttachments.vue";
import { useAiChatClientKey } from "@/composables/useAiChatClientKey";
import type { AppLocale } from "@/i18n";
import type { IntakePreview, IntakeRequestDetail } from "@/types/intake";
import type {
  AiChatSessionDetail,
  AiChatSessionListItem,
  AiChatSessionReplyResponse,
  ChatTurn,
} from "@/types/aiChat";
import { waitForLocalAgentTyping } from "@/utils/typingDelay";

type SessionStatus = "active" | "pending_confirm" | "completed";

type SessionState = {
  turns: ChatTurn[];
  status: SessionStatus;
  dialogueStep: string | null;
  preview: IntakePreview | null;
  result: IntakeRequestDetail | null;
  replying: boolean;
  fetching: boolean;
  hydrated: boolean;
  resultModalOpen: boolean;
};

function createChatTurn(
  partial: Pick<ChatTurn, "role" | "message"> &
    Partial<Pick<ChatTurn, "id" | "detected_language" | "attachments">>,
): ChatTurn {
  return {
    id: partial.id ?? crypto.randomUUID(),
    role: partial.role,
    message: partial.message,
    detected_language: partial.detected_language ?? null,
    attachments: partial.attachments ?? [],
  };
}

function toChatTurns(
  turns: Array<{
    role: "bot" | "user";
    message: string;
    created_at?: string;
    step_key?: string | null;
    attachments?: import("@/types/intake").IntakeAttachment[];
  }>,
): ChatTurn[] {
  return turns.map((turn, index) =>
    createChatTurn({
      id: `${turn.created_at ?? "turn"}-${index}-${turn.role}`,
      role: turn.role,
      message: turn.message,
      attachments: turn.attachments ?? [],
    }),
  );
}

function emptySessionState(): SessionState {
  return {
    turns: [],
    status: "active",
    dialogueStep: null,
    preview: null,
    result: null,
    replying: false,
    fetching: false,
    hydrated: false,
    resultModalOpen: false,
  };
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

function isPendingSession(id: string | null): boolean {
  return id !== null && id.startsWith("pending-");
}

function createPendingSessionId(): string {
  return `pending-${crypto.randomUUID()}`;
}

function mapSessionStatus(status: AiChatSessionDetail["status"]): SessionStatus {
  if (status === "completed") {
    return "completed";
  }
  if (status === "pending_confirm") {
    return "pending_confirm";
  }
  return "active";
}

export function useAiChatSession(getLocale: () => AppLocale) {
  const clientKey = useAiChatClientKey();
  const sessions = ref<AiChatSessionListItem[]>([]);
  const sessionId = ref<string | null>(null);
  const sessionStates = reactive(new Map<string, SessionState>());
  const inflightTickets = reactive(new Map<string, number>());
  const confirming = ref(false);
  const error = ref<string | null>(null);
  const initialized = ref(false);
  const deletingSessionId = ref<string | null>(null);
  const attachments = ref<DraftAttachment[]>([]);
  const attachmentsBySession = new Map<string, DraftAttachment[]>();

  function ensureState(id: string): SessionState {
    let state = sessionStates.get(id);
    if (!state) {
      state = emptySessionState();
      sessionStates.set(id, state);
    }
    return state;
  }

  function nextTicket(sessionKey: string): number {
    const ticket = (inflightTickets.get(sessionKey) ?? 0) + 1;
    inflightTickets.set(sessionKey, ticket);
    return ticket;
  }

  function isCurrentTicket(sessionKey: string, ticket: number): boolean {
    return inflightTickets.get(sessionKey) === ticket;
  }

  const activeState = computed(() => {
    const id = sessionId.value;
    return id ? ensureState(id) : null;
  });

  const turns = computed(() => activeState.value?.turns ?? []);
  const status = computed<"idle" | SessionStatus>(() => {
    if (!sessionId.value) {
      return "idle";
    }
    return activeState.value?.status ?? "active";
  });
  const preview = computed(() => activeState.value?.preview ?? null);
  const result = computed(() => activeState.value?.result ?? null);
  const resultModalOpen = computed(() => activeState.value?.resultModalOpen ?? false);
  const replying = computed(() => activeState.value?.replying ?? false);
  const chatBusy = computed(
    () => Boolean(activeState.value?.replying || activeState.value?.fetching),
  );
  const pendingConfirm = computed(
    () => status.value === "pending_confirm" && preview.value !== null,
  );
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

  async function applySessionDetail(id: string, detail: AiChatSessionDetail) {
    const state = ensureState(id);
    state.turns = toChatTurns(detail.turns);
    state.status = mapSessionStatus(detail.status);
    state.dialogueStep = detail.current_step;
    state.preview = null;
    state.result = null;
    state.resultModalOpen = false;
    state.hydrated = true;

    if (detail.intake_request_id) {
      state.result = await getRequest(detail.intake_request_id);
    } else if (detail.status === "pending_confirm" && detail.intake_preview) {
      state.preview = detail.intake_preview;
      state.resultModalOpen = sessionId.value === id;
    }
  }

  async function refreshSessionFromServer(id: string, { foreground = false } = {}) {
    const state = ensureState(id);
    if (foreground) {
      state.fetching = true;
    }
    try {
      const detail = await getAiChatSession(id);
      await applySessionDetail(id, detail);
    } catch (err) {
      if (sessionId.value === id) {
        error.value = formatApiError(err);
      }
    } finally {
      ensureState(id).fetching = false;
    }
  }

  async function loadSession(id: string) {
    if (sessionId.value) {
      stashAttachments(sessionId.value);
    }

    sessionId.value = id;
    error.value = null;
    restoreAttachments(id);

    const state = ensureState(id);
    if (state.hydrated) {
      if (state.status === "pending_confirm" && state.preview) {
        state.resultModalOpen = true;
      }
      void refreshSessionFromServer(id);
      return;
    }

    await refreshSessionFromServer(id, { foreground: true });
  }

  function applyReplyResponse(sessionKey: string, response: AiChatSessionReplyResponse) {
    const state = ensureState(sessionKey);

    const lastTurn = state.turns[state.turns.length - 1];
    if (lastTurn?.role === "user") {
      if (response.user_message) {
        lastTurn.message = response.user_message;
      }
      if (response.user_attachments?.length) {
        lastTurn.attachments = response.user_attachments;
      }
    }

    if (response.step) {
      state.dialogueStep = response.step;
    }

    if (response.done && response.intake_preview) {
      state.status = "pending_confirm";
      state.preview = response.intake_preview;
      state.resultModalOpen = sessionId.value === sessionKey;
      if (response.bot_message) {
        state.turns.push(
          createChatTurn({
            role: "bot",
            message: response.bot_message,
          }),
        );
      }
      return;
    }

    if (response.bot_message) {
      state.turns.push(
        createChatTurn({
          role: "bot",
          message: response.bot_message,
        }),
      );
    }
  }

  async function createNew() {
    if (sessionId.value) {
      stashAttachments(sessionId.value);
    }

    error.value = null;
    clearAttachments();

    const pendingId = createPendingSessionId();
    const bootstrapTicket = nextTicket(pendingId);
    const pendingState = ensureState(pendingId);
    pendingState.turns = [];
    pendingState.status = "active";
    pendingState.dialogueStep = null;
    pendingState.preview = null;
    pendingState.result = null;
    pendingState.resultModalOpen = false;
    pendingState.replying = true;
    pendingState.fetching = false;
    pendingState.hydrated = true;

    sessionId.value = pendingId;

    try {
      const startedAt = Date.now();
      const response = await createAiChatSession(getLocale());
      if (!isCurrentTicket(pendingId, bootstrapTicket)) {
        return;
      }

      const realId = response.session_id;
      const realState = ensureState(realId);
      realState.dialogueStep = response.step;
      realState.status = "active";
      realState.hydrated = true;
      realState.replying = true;

      await waitForLocalAgentTyping(response.step, startedAt);
      if (!isCurrentTicket(pendingId, bootstrapTicket)) {
        realState.replying = false;
        sessionStates.delete(pendingId);
        return;
      }

      realState.turns = [
        createChatTurn({
          role: "bot",
          message: response.bot_message,
        }),
      ];
      realState.replying = false;
      sessionStates.delete(pendingId);

      if (sessionId.value === pendingId) {
        sessionId.value = realId;
        restoreAttachments(realId);
      }

      void refreshSessions();
    } catch (err) {
      sessionStates.delete(pendingId);
      if (sessionId.value === pendingId) {
        sessionId.value = null;
        error.value = formatApiError(err);
      }
    } finally {
      if (isCurrentTicket(pendingId, bootstrapTicket)) {
        pendingState.replying = false;
      }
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
    error.value = null;
    try {
      await refreshSessions();
      initialized.value = true;
      await ensureDefaultSession();
    } catch (err) {
      error.value = formatApiError(err);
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
    deletingSessionId.value = id;
    error.value = null;
    try {
      await deleteAiChatSession(id);
      attachmentsBySession.delete(id);
      sessionStates.delete(id);
      inflightTickets.delete(id);
      await refreshSessions();
      if (sessionId.value === id) {
        const nextId = pickDefaultSessionId(sessions.value);
        if (nextId) {
          await loadSession(nextId);
        } else {
          sessionId.value = null;
          clearAttachments();
        }
      }
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      deletingSessionId.value = null;
    }
  }

  async function send(message: string) {
    const requestSessionId = sessionId.value;
    if (
      !requestSessionId ||
      isPendingSession(requestSessionId) ||
      status.value === "completed"
    ) {
      return;
    }

    const state = ensureState(requestSessionId);
    if (state.replying || state.fetching) {
      return;
    }

    if (state.status === "pending_confirm") {
      await dismissPreview();
      if (ensureState(requestSessionId).status !== "active") {
        return;
      }
    }

    const trimmed = message.trim();
    const files = attachments.value.map((item) => item.file);
    if (!trimmed && !files.length) {
      return;
    }

    const ticket = nextTicket(requestSessionId);
    state.replying = true;
    if (sessionId.value === requestSessionId) {
      error.value = null;
    }

    state.turns.push(
      createChatTurn({
        role: "user",
        message: trimmed,
      }),
    );

    if (sessionId.value === requestSessionId) {
      clearAttachments();
      attachmentsBySession.delete(requestSessionId);
    } else {
      attachmentsBySession.delete(requestSessionId);
    }

    const stepBeforeReply = state.dialogueStep;
    try {
      const startedAt = Date.now();
      const response = await replyToAiChatSession(requestSessionId, trimmed, files);
      if (!isCurrentTicket(requestSessionId, ticket)) {
        return;
      }

      applyReplyResponse(requestSessionId, response);
      await waitForLocalAgentTyping(stepBeforeReply, startedAt);
      if (!isCurrentTicket(requestSessionId, ticket)) {
        return;
      }

      void refreshSessions();
    } catch (err) {
      if (!isCurrentTicket(requestSessionId, ticket)) {
        return;
      }
      const failedState = ensureState(requestSessionId);
      if (failedState.turns.at(-1)?.role === "user") {
        failedState.turns = failedState.turns.slice(0, -1);
      }
      if (sessionId.value === requestSessionId) {
        error.value = formatApiError(err);
      }
    } finally {
      if (isCurrentTicket(requestSessionId, ticket)) {
        ensureState(requestSessionId).replying = false;
      }
    }
  }

  async function dismissPreview() {
    const currentId = sessionId.value;
    if (!currentId) {
      return;
    }

    const state = ensureState(currentId);
    state.resultModalOpen = false;

    if (state.status === "pending_confirm") {
      try {
        const detail = await dismissAiChatPreview(currentId);
        await applySessionDetail(currentId, detail);
        await refreshSessions();
        return;
      } catch (err) {
        error.value = formatApiError(err);
        state.resultModalOpen = true;
        return;
      }
    }

    state.preview = null;
    state.result = null;
  }

  async function confirm() {
    const currentId = sessionId.value;
    if (!currentId || confirming.value || status.value !== "pending_confirm") {
      return;
    }

    confirming.value = true;
    error.value = null;

    try {
      const files = attachments.value.map((item) => item.file);
      const response = await confirmAiChatSession(currentId, files);
      const state = ensureState(currentId);
      state.status = "completed";
      state.result = response.intake_request;
      state.preview = null;
      state.resultModalOpen = false;
      attachmentsBySession.delete(currentId);
      clearAttachments();

      const detail = await getAiChatSession(currentId);
      await applySessionDetail(currentId, detail);

      await refreshSessions();
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      confirming.value = false;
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
    deletingSessionId,
    chatBusy,
    replying,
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
  };
}
