<script setup lang="ts">
import { computed, watch } from "vue";
import {
  ChatBubbleLeftRightIcon,
  PlusIcon,
  TrashIcon,
} from "@heroicons/vue/24/outline";

import IntakeResultPanel from "@/components/IntakeResultPanel.vue";
import AppModal from "@/components/AppModal.vue";
import AiChat from "@/components/AiChat.vue";
import LocaleSurface from "@/components/LocaleSurface.vue";
import { useI18n } from "@/composables/useI18n";
import { useAiChatSession } from "@/composables/useAiChatSession";

const props = defineProps<{
  active: boolean;
}>();

const { t, currentLocale } = useI18n();
const {
  sessions,
  sessionId,
  turns,
  status,
  pendingConfirm,
  modalResult,
  resultModalOpen,
  loading,
  confirming,
  error,
  attachments,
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
} = useAiChatSession(() => currentLocale.value);

const isPreview = computed(() => pendingConfirm.value && modalResult.value !== null);

watch(
  () => props.active,
  (isActive) => {
    if (isActive) {
      void activate();
    }
  },
  { immediate: true },
);
</script>

<template>
  <div class="intake-panel voice-intake-panel">
    <p v-if="error" class="alert-error intake-panel-alert">{{ error }}</p>

    <div class="voice-intake-layout">
      <LocaleSurface stretch inner-class="voice-intake-locale-layout">
      <aside class="voice-session-rail" :aria-label="t('voice.chatsLabel')">
        <button
          type="button"
          class="voice-session-new"
          :title="t('voice.newChat')"
          :disabled="loading"
          @click="createNew"
        >
          <span class="voice-session-new-icon" aria-hidden="true">
            <PlusIcon class="icon-sm" />
          </span>
          <span class="voice-session-new-label">{{ t("voice.newChat") }}</span>
        </button>

        <TransitionGroup name="list" tag="ul" class="voice-session-list">
          <li v-for="session in sessions" :key="session.session_id" class="voice-session-list-item">
              <button
                type="button"
                class="voice-session-item"
                :class="{ 'voice-session-item-active': session.session_id === sessionId }"
                :disabled="loading"
                @click="switchSession(session.session_id)"
              >
                <span class="voice-session-item-title">{{ session.title }}</span>
                <span class="voice-session-item-status">{{ t(`voice.status.${session.status}`) }}</span>
              </button>
              <button
                type="button"
                class="voice-session-delete"
                :aria-label="t('voice.deleteChat')"
                :disabled="loading"
                @click="removeSession(session.session_id)"
              >
                <TrashIcon class="icon-sm" aria-hidden="true" />
              </button>
            </li>
        </TransitionGroup>
      </aside>

      <div class="voice-chat-column">
        <div v-if="pendingConfirm" class="voice-confirm-banner">
          <p>{{ t("result.previewTitle") }}</p>
          <button type="button" class="btn-primary btn-sm" @click="openPreviewModal">
            {{ t("result.confirm") }}
          </button>
        </div>

        <Transition name="panel-rise" mode="out-in">
          <div v-if="!sessionId" key="empty" class="voice-chat-empty">
            <ChatBubbleLeftRightIcon class="voice-chat-empty-icon" aria-hidden="true" />
            <p class="voice-chat-empty-title">{{ t("voice.emptyStateTitle") }}</p>
            <p class="voice-chat-empty-meta">{{ t("voice.emptyStateMeta") }}</p>
          </div>
          <AiChat
            v-else
            :key="sessionId"
            embedded
            :turns="turns"
            :attachments="attachments"
            :loading="loading"
            :compose-locked="status === 'completed' || status === 'pending_confirm'"
            :attachments-locked="status === 'completed'"
            @send="send"
            @attach="addAttachments"
            @remove-attachment="removeAttachment"
          />
        </Transition>
      </div>
      </LocaleSurface>
    </div>

    <AppModal
      :open="resultModalOpen"
      :title="isPreview ? t('result.previewTitle') : t('result.title')"
      @close="dismissPreview"
    >
      <IntakeResultPanel v-if="modalResult" :result="modalResult" variant="modal" />
      <template v-if="isPreview" #footer>
        <LocaleSurface>
        <div class="modal-actions">
          <button type="button" class="btn-primary" :disabled="confirming" @click="confirm">
            {{ confirming ? t("result.confirming") : t("result.confirm") }}
          </button>
        </div>
        </LocaleSurface>
      </template>
    </AppModal>
  </div>
</template>
