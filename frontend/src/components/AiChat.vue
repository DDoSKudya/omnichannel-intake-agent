<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import {
  ChatBubbleLeftRightIcon,
  MicrophoneIcon,
  PaperAirplaneIcon,
  PaperClipIcon,
  StopIcon,
} from "@heroicons/vue/24/outline";

import AttachmentPreviewModal from "@/components/AttachmentPreviewModal.vue";
import IntakeDraftAttachments, {
  type DraftAttachment,
} from "@/components/intake/IntakeDraftAttachments.vue";
import LocaleText from "@/components/LocaleText.vue";
import { attachmentUrl } from "@/api/requests";
import { useI18n } from "@/composables/useI18n";
import { type SpeechLocaleMode, useSpeechToText } from "@/composables/useSpeechToText";
import { compactSpokenPhoneDigits } from "@/utils/spokenPhone";
import type { ChatTurn } from "@/types/aiChat";
import type { IntakeAttachment } from "@/types/intake";
import { fileExtension } from "@/utils/fileExtension";

const props = defineProps<{
  turns: ChatTurn[];
  sessionKey?: string | null;
  attachments?: DraftAttachment[];
  loading?: boolean;
  embedded?: boolean;
  composeLocked?: boolean;
  attachmentsLocked?: boolean;
}>();

const emit = defineEmits<{
  send: [message: string];
  attach: [files: File[]];
  removeAttachment: [id: string];
}>();

const attachments = computed(() => props.attachments ?? []);

const { t } = useI18n();
const draft = ref("");
const draftBeforeDictation = ref("");
const draftInputRef = ref<HTMLTextAreaElement | null>(null);
const fileInputRef = ref<HTMLInputElement | null>(null);
const chatRef = ref<HTMLElement | null>(null);
const dictationDurationMs = ref(0);

let dictationStartedAt = 0;
let dictationTimerId: ReturnType<typeof setInterval> | null = null;

const {
  supported: sttSupported,
  listening: dictating,
  speechMode,
  setSpeechMode,
  stop: stopStt,
  listenContinuous,
} = useSpeechToText("auto");

onBeforeUnmount(() => {
  clearDictationTimer();
  stopStt();
});

const recordingLabel = computed(() => {
  const seconds = Math.max(1, Math.round(dictationDurationMs.value / 1000));
  return t("voice.recording", { seconds });
});

const canSubmit = computed(
  () =>
    (Boolean(draft.value.trim()) || attachments.value.length > 0) &&
    !props.loading &&
    !dictating.value &&
    !props.composeLocked,
);

const previewAttachment = ref<IntakeAttachment | null>(null);
const previewOpen = ref(false);

function openAttachmentPreview(attachment: IntakeAttachment) {
  previewAttachment.value = attachment;
  previewOpen.value = true;
}

function closeAttachmentPreview() {
  previewOpen.value = false;
  previewAttachment.value = null;
}

async function scrollToBottom(smooth: boolean) {
  await nextTick();
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      const element = chatRef.value;
      if (!element) {
        return;
      }
      const top = element.scrollHeight;
      if (smooth) {
        element.scrollTo({ top, behavior: "smooth" });
      } else {
        element.scrollTop = top;
      }
    });
  });
}

watch(
  () => props.sessionKey,
  () => {
    void scrollToBottom(false);
  },
);

watch(
  () => props.turns.length,
  async (length, previousLength) => {
    if (previousLength === undefined) {
      return;
    }
    await scrollToBottom(length > previousLength);
  },
);

watch(
  () => props.loading,
  async (isLoading, wasLoading) => {
    if (wasLoading && !isLoading) {
      await scrollToBottom(false);
    }
  },
);

onMounted(() => {
  void scrollToBottom(false);
});

watch(draft, async () => {
  await nextTick();
  resizeDraft();
});

function resizeDraft() {
  const element = draftInputRef.value;
  if (!element) {
    return;
  }
  element.style.height = "auto";
  element.style.height = `${Math.min(element.scrollHeight, 120)}px`;
}

function clearDictationTimer() {
  if (dictationTimerId !== null) {
    clearInterval(dictationTimerId);
    dictationTimerId = null;
  }
}

function startDictationTimer() {
  dictationStartedAt = Date.now();
  dictationDurationMs.value = 0;
  clearDictationTimer();
  dictationTimerId = setInterval(() => {
    dictationDurationMs.value = Date.now() - dictationStartedAt;
  }, 200);
}

function onTranscript(text: string) {
  if (!text.trim()) {
    return;
  }
  draft.value = compactSpokenPhoneDigits(text);
  void nextTick(resizeDraft);
}

function toggleDictation() {
  if (props.loading || props.composeLocked || !sttSupported.value) {
    return;
  }

  if (dictating.value) {
    stopStt();
    clearDictationTimer();
    draft.value = draftBeforeDictation.value;
    void nextTick(resizeDraft);
    return;
  }

  draftBeforeDictation.value = draft.value;
  const started = listenContinuous((text, _isFinal) => onTranscript(text));
  if (!started) {
    return;
  }
  startDictationTimer();
}

function selectSpeechMode(mode: SpeechLocaleMode) {
  setSpeechMode(mode);
}

function submit() {
  const message = draft.value.trim();
  if (!message || props.loading || dictating.value || props.composeLocked) {
    return;
  }

  emit("send", message);
  draft.value = "";
  void nextTick(resizeDraft);
}

function openFilePicker() {
  fileInputRef.value?.click();
}

function onFilesSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = input.files;
  if (!files?.length) {
    return;
  }

  emit("attach", Array.from(files));
  input.value = "";
}

function languageBadge(turn: ChatTurn): string | null {
  if (turn.role !== "user" || !turn.detected_language) {
    return null;
  }
  return turn.detected_language.toUpperCase();
}
</script>

<template>
  <div class="voice-shell form-panel" :class="{ 'intake-embedded-form': embedded }">
    <header v-if="!embedded" class="form-panel-header">
      <div class="intake-panel-heading">
        <span class="intake-channel-badge">
          <LocaleText k="intake.voiceTab" inline />
        </span>
        <h2 class="form-panel-title">
          <LocaleText k="voice.sessionTitle" inline />
        </h2>
        <p class="form-panel-meta">
          <LocaleText k="voice.sessionMeta" inline />
        </p>
      </div>
      <ChatBubbleLeftRightIcon
        v-if="!embedded"
        class="intake-panel-icon"
        aria-hidden="true"
      />
    </header>

    <div class="intake-chat-frame">
      <div ref="chatRef" class="voice-thread">
        <div v-if="!turns.length && loading" class="voice-empty">
          <div v-if="embedded" class="voice-typing" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>
          <span v-else class="loading-spinner" aria-hidden="true" />
        </div>

        <TransitionGroup name="bubble" tag="div" class="voice-messages">
          <div
            v-for="turn in turns"
            :key="turn.id"
            class="voice-bubble"
            :class="turn.role === 'user' ? 'voice-bubble-user' : 'voice-bubble-bot'"
          >
            <div class="voice-bubble-head">
              <span class="voice-bubble-role">
                <LocaleText :k="`detail.roles.${turn.role}`" inline />
              </span>
              <span v-if="languageBadge(turn)" class="voice-lang-badge">{{ languageBadge(turn) }}</span>
            </div>
            <p v-if="turn.message">{{ turn.message }}</p>
            <ul v-if="turn.attachments?.length" class="voice-bubble-attachments">
              <li v-for="attachment in turn.attachments" :key="attachment.id">
                <button
                  type="button"
                  class="voice-bubble-attachment"
                  :title="attachment.original_filename"
                  @click="openAttachmentPreview(attachment)"
                >
                  <img
                    v-if="attachment.is_image"
                    :src="attachmentUrl(attachment.download_url)"
                    :alt="attachment.original_filename"
                    class="voice-bubble-attachment-image"
                  />
                  <span v-else class="voice-bubble-attachment-file">
                    {{ fileExtension(attachment.original_filename) }}
                  </span>
                </button>
              </li>
            </ul>
          </div>
        </TransitionGroup>

        <Transition name="bubble">
          <div
            v-if="loading && turns.length"
            class="voice-bubble voice-bubble-bot voice-typing-bubble"
            aria-hidden="true"
          >
            <div class="voice-typing">
              <span /><span /><span />
            </div>
          </div>
        </Transition>
      </div>
    </div>

    <form
      class="voice-compose intake-voice-compose"
      :class="{ 'voice-compose-locked': composeLocked }"
      :aria-disabled="composeLocked"
      @submit.prevent="submit"
    >
      <p class="intake-compose-hint">
        <LocaleText
          :k="composeLocked ? 'voice.composeLocked' : sttSupported ? 'voice.speechHintRecord' : 'voice.speechUnsupported'"
          inline
        />
      </p>

      <div class="intake-compose-toolbar">
        <div class="compose-field">
          <textarea
            id="voice-reply"
            ref="draftInputRef"
            v-model="draft"
            rows="1"
            class="field intake-compose-input intake-compose-textarea"
            :placeholder="t('voice.placeholder')"
            :disabled="loading || composeLocked"
            :aria-label="t('voice.replyLabel')"
            @input="resizeDraft"
          />
        </div>

        <div class="voice-compose-side-tools">
          <div v-if="attachments.length" class="voice-compose-attachments-inline">
            <span
              class="intake-attachment-count"
              :title="t('textIntake.attachmentCount', { count: attachments.length })"
            >
              {{ attachments.length }}
            </span>
            <div
              v-wheel-scroll
              class="intake-attachment-scroll voice-compose-attachment-scroll"
            >
              <IntakeDraftAttachments
                inline
                :items="attachments"
                @remove="emit('removeAttachment', $event)"
              />
            </div>
          </div>

          <div
            v-if="sttSupported"
            class="intake-speech-lang"
            role="group"
            :aria-label="t('voice.speechLang')"
          >
            <button
              type="button"
              class="intake-speech-lang-btn"
              :class="{ 'intake-speech-lang-btn-active': speechMode === 'auto' }"
              :aria-pressed="speechMode === 'auto'"
              :disabled="loading || dictating || composeLocked"
              @click="selectSpeechMode('auto')"
            >
              <LocaleText k="voice.speechAuto" inline />
            </button>
            <button
              type="button"
              class="intake-speech-lang-btn"
              :class="{ 'intake-speech-lang-btn-active': speechMode === 'ru-RU' }"
              :aria-pressed="speechMode === 'ru-RU'"
              :disabled="loading || dictating || composeLocked"
              @click="selectSpeechMode('ru-RU')"
            >
              {{ t("voice.speechRu") }}
            </button>
            <button
              type="button"
              class="intake-speech-lang-btn"
              :class="{ 'intake-speech-lang-btn-active': speechMode === 'en-US' }"
              :aria-pressed="speechMode === 'en-US'"
              :disabled="loading || dictating || composeLocked"
              @click="selectSpeechMode('en-US')"
            >
              {{ t("voice.speechEn") }}
            </button>
          </div>

          <button
            v-if="sttSupported"
            type="button"
            class="intake-mic-btn"
            :class="{ 'intake-mic-btn-active': dictating }"
            :aria-label="dictating ? t('voice.stopRecording') : t('voice.startRecording')"
            :title="dictating ? t('voice.stopRecording') : t('voice.startRecording')"
            :disabled="loading || composeLocked"
            @click="toggleDictation"
          >
            <StopIcon v-if="dictating" class="icon-sm" aria-hidden="true" />
            <MicrophoneIcon v-else class="icon-sm" aria-hidden="true" />
          </button>

          <Transition name="recording-pill">
            <div v-if="dictating" class="voice-recording-pill" aria-live="polite">
              <span class="voice-recording-dot" aria-hidden="true" />
              <span>{{ recordingLabel }}</span>
            </div>
          </Transition>
        </div>

        <input
          ref="fileInputRef"
          type="file"
          class="sr-only"
          multiple
          accept="image/*,.pdf,.doc,.docx,.txt,.xlsx,.xls"
          @change="onFilesSelected"
        />
        <button
          type="button"
          class="intake-icon-btn intake-action-btn"
          :aria-label="t('textIntake.attachFiles')"
          :title="t('textIntake.attachFiles')"
          :disabled="loading || attachmentsLocked"
          @click="openFilePicker"
        >
          <PaperClipIcon class="icon-sm" aria-hidden="true" />
        </button>
        <button
          type="submit"
          class="btn-primary intake-action-btn intake-composer-send"
          :disabled="!canSubmit"
          :title="loading ? t('voice.sending') : t('voice.send')"
          :aria-label="loading ? t('voice.sending') : t('voice.send')"
        >
          <PaperAirplaneIcon class="icon-sm" aria-hidden="true" />
          <span class="intake-send-label">
            <LocaleText :k="loading ? 'voice.sending' : 'voice.send'" inline />
          </span>
        </button>
      </div>
    </form>

    <AttachmentPreviewModal
      :open="previewOpen"
      :attachment="previewAttachment"
      @close="closeAttachmentPreview"
    />
  </div>
</template>
