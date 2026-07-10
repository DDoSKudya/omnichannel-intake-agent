<script setup lang="ts">
import { computed } from "vue";
import { ArrowDownTrayIcon, DocumentIcon } from "@heroicons/vue/24/outline";

import AppModal from "@/components/AppModal.vue";
import LocaleSurface from "@/components/LocaleSurface.vue";
import { attachmentUrl } from "@/api/requests";
import { useI18n } from "@/composables/useI18n";
import type { IntakeAttachment } from "@/types/intake";

const props = defineProps<{
  open: boolean;
  attachment: IntakeAttachment | null;
}>();

const emit = defineEmits<{
  close: [];
}>();

const { t, formatDate } = useI18n();

const fileUrl = computed(() =>
  props.attachment ? attachmentUrl(props.attachment.download_url) : "",
);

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
  <AppModal
    :open="open"
    size="large"
    body-fit
    :title="attachment?.original_filename ?? t('attachments.previewTitle')"
    @close="emit('close')"
  >
    <div v-if="attachment" class="attachment-preview">
      <div class="attachment-preview-stage">
        <img
          v-if="attachment.is_image"
          :src="fileUrl"
          :alt="attachment.original_filename"
          class="attachment-preview-image"
        />
        <div v-else class="attachment-preview-doc">
          <DocumentIcon class="attachment-preview-doc-icon" aria-hidden="true" />
          <p>{{ attachment.original_filename }}</p>
        </div>
      </div>

      <LocaleSurface>
      <footer class="attachment-preview-footer">
        <dl class="attachment-meta">
          <div>
            <dt>{{ t("attachments.type") }}</dt>
            <dd>{{ attachment.content_type }}</dd>
          </div>
          <div>
            <dt>{{ t("attachments.size") }}</dt>
            <dd>{{ formatSize(attachment.size_bytes) }}</dd>
          </div>
          <div>
            <dt>{{ t("attachments.uploaded") }}</dt>
            <dd>{{ formatDate(attachment.created_at) }}</dd>
          </div>
        </dl>

        <a :href="fileUrl" class="btn-primary attachment-download" download>
          <ArrowDownTrayIcon class="icon-sm" aria-hidden="true" />
          {{ t("attachments.download") }}
        </a>
      </footer>
      </LocaleSurface>
    </div>
  </AppModal>
</template>
