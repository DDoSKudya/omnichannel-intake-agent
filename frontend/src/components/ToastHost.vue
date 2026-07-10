<script setup lang="ts">
import {
  CheckCircleIcon,
  ExclamationCircleIcon,
  XMarkIcon,
} from "@heroicons/vue/24/outline";

import { useI18n } from "@/composables/useI18n";
import { useToast } from "@/composables/useToast";

const { t } = useI18n();
const { toasts, dismiss } = useToast();
</script>

<template>
  <div class="toast-host" aria-live="polite">
    <TransitionGroup class="toast-stack" name="toast" tag="div">
      <article
        v-for="toast in toasts"
        :key="toast.id"
        class="toast"
        :class="`toast-${toast.variant}`"
        role="status"
      >
        <span class="toast-icon-wrap" aria-hidden="true">
          <CheckCircleIcon v-if="toast.variant === 'success'" class="toast-icon" />
          <ExclamationCircleIcon v-else class="toast-icon" />
        </span>
        <p class="toast-message">{{ toast.message }}</p>
        <button
          class="toast-close"
          type="button"
          :aria-label="t('common.close')"
          @click="dismiss(toast.id)"
        >
          <XMarkIcon class="toast-close-icon" />
        </button>
      </article>
    </TransitionGroup>
  </div>
</template>
