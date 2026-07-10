<script setup lang="ts">
import { PaperClipIcon } from "@heroicons/vue/24/outline";

import LocaleText from "@/components/LocaleText.vue";

defineProps<{
  count?: number;
}>();
</script>

<template>
  <span class="badge badge-accent badge-with-icon">
    <PaperClipIcon class="badge-icon" aria-hidden="true" />
    <LocaleText k="badges.attachments" inline />
  </span>
</template>
