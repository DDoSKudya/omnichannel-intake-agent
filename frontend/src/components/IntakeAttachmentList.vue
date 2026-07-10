<script setup lang="ts">
import { ref } from "vue";
import { ArrowDownTrayIcon } from "@heroicons/vue/24/outline";

import AttachmentPreviewModal from "@/components/AttachmentPreviewModal.vue";
import { attachmentUrl } from "@/api/requests";
import { useI18n } from "@/composables/useI18n";
import type { IntakeAttachment } from "@/types/intake";
import { fileExtension } from "@/utils/fileExtension";

withDefaults(
  defineProps<{
    attachments: IntakeAttachment[];
    variant?: "default" | "detail" | "document" | "sidebar";
  }>(),
  { variant: "default" },
);

const { t } = useI18n();
const preview = ref<IntakeAttachment | null>(null);
const previewOpen = ref(false);

function openPreview(attachment: IntakeAttachment) {
  preview.value = attachment;
  previewOpen.value = true;
}

function closePreview() {
  previewOpen.value = false;
  preview.value = null;
}

function formatSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
</script>

<template>
  <section
    v-if="attachments.length"
    class="attachment-section"
    :class="{
      'attachment-section-detail': variant === 'detail',
      'attachment-section-document': variant === 'document',
      'attachment-section-sidebar': variant === 'sidebar',
    }"
  >
    <h2 v-if="variant !== 'sidebar'" class="request-detail-section-title">{{ t("attachments.title") }}</h2>

    <ul
      class="attachment-grid"
      :class="{
        'attachment-grid-document': variant === 'document',
        'attachment-grid-sidebar': variant === 'sidebar',
      }"
    >
      <li v-for="item in attachments" :key="item.id" class="attachment-card">
        <button type="button" class="attachment-card-preview" @click="openPreview(item)">
          <span class="attachment-card-ext">{{ fileExtension(item.original_filename) }}</span>
        </button>

        <div class="attachment-card-body">
          <p class="attachment-card-name">{{ item.original_filename }}</p>
          <p class="attachment-card-meta">{{ formatSize(item.size_bytes) }}</p>
        </div>

        <a
          :href="attachmentUrl(item.download_url)"
          class="attachment-card-download intake-action-btn"
          :download="item.original_filename"
          :aria-label="t('attachments.download')"
          @click.stop
        >
          <ArrowDownTrayIcon class="icon-sm" aria-hidden="true" />
        </a>
      </li>
    </ul>

    <AttachmentPreviewModal :open="previewOpen" :attachment="preview" @close="closePreview" />
  </section>
</template>
