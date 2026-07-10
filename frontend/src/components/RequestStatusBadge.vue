<script setup lang="ts">
import LocaleText from "@/components/LocaleText.vue";
import type { RequestStatus } from "@/types/intake";

defineProps<{
  status: RequestStatus;
}>();
</script>

<template>
  <span class="badge request-status-badge" :class="`request-status-${status}`">
    <LocaleText :k="`requestStatus.${status}`" inline />
  </span>
</template>
