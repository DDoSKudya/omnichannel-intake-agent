<script setup lang="ts">
import { CheckCircleIcon, XCircleIcon } from "@heroicons/vue/24/outline";

import { useI18n } from "@/composables/useI18n";

defineProps<{
  available: boolean;
  label: string;
}>();

const { t } = useI18n();
</script>

<template>
  <span class="provider-pill" :class="available ? 'provider-pill-on' : 'provider-pill-off'">
    <CheckCircleIcon v-if="available" class="provider-status-icon" aria-hidden="true" />
    <XCircleIcon v-else class="provider-status-icon" aria-hidden="true" />
    {{ label }}: {{ available ? t("badges.available") : t("badges.unavailable") }}
  </span>
</template>
