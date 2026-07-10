<script setup lang="ts">
import { onBeforeUnmount, watch } from "vue";
import { XMarkIcon } from "@heroicons/vue/24/outline";

import { useI18n } from "@/composables/useI18n";
import { fileExtension } from "@/utils/fileExtension";

export type DraftAttachment = {
  id: string;
  file: File;
  previewUrl: string | null;
};

const props = defineProps<{
  items: DraftAttachment[];
  inline?: boolean;
}>();

const emit = defineEmits<{
  remove: [id: string];
}>();

const { t } = useI18n();

function isImage(file: File): boolean {
  return file.type.startsWith("image/");
}

onBeforeUnmount(() => {
  for (const item of props.items) {
    if (item.previewUrl) {
      URL.revokeObjectURL(item.previewUrl);
    }
  }
});

watch(
  () => props.items,
  (next, prev) => {
    const nextIds = new Set(next.map((item) => item.id));
    for (const item of prev ?? []) {
      if (!nextIds.has(item.id) && item.previewUrl) {
        URL.revokeObjectURL(item.previewUrl);
      }
    }
  },
);
</script>

<template>
  <ul
    v-if="items.length"
    class="intake-attachment-list"
    :class="{ 'intake-attachment-list-inline': inline }"
  >
    <li
      v-for="item in items"
      :key="item.id"
      class="intake-attachment-chip"
      :class="{
        'intake-attachment-chip-image': isImage(item.file),
        'intake-attachment-chip-inline': inline,
      }"
    >
      <div class="intake-attachment-preview" :title="item.file.name">
        <img
          v-if="item.previewUrl"
          :src="item.previewUrl"
          :alt="item.file.name"
          class="intake-attachment-thumb"
        />
        <span v-else class="intake-attachment-ext">{{ fileExtension(item.file.name) }}</span>
        <button
          type="button"
          class="intake-attachment-remove-overlay"
          :aria-label="t('textIntake.removeAttachment', { name: item.file.name })"
          @click="emit('remove', item.id)"
        >
          <XMarkIcon class="icon-sm" aria-hidden="true" />
        </button>
      </div>
      <span v-if="!inline && !isImage(item.file)" class="intake-attachment-name">{{ item.file.name }}</span>
      <button
        v-if="!inline && !isImage(item.file)"
        type="button"
        class="intake-attachment-remove"
        :aria-label="t('textIntake.removeAttachment', { name: item.file.name })"
        @click="emit('remove', item.id)"
      >
        <XMarkIcon class="icon-sm" aria-hidden="true" />
      </button>
    </li>
  </ul>
</template>
