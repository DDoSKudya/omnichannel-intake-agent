<script setup lang="ts">
import { computed } from "vue";

import { useI18n } from "@/composables/useI18n";

const props = defineProps<{
  title: string;
  meta?: string;
  fill?: boolean;
}>();

const { currentLocale } = useI18n();
const titleTransitionKey = computed(() => `${currentLocale.value}:${props.title}`);
const metaTransitionKey = computed(() =>
  props.meta ? `${currentLocale.value}:${props.meta}` : null,
);
</script>

<template>
  <div class="board-page" :class="{ 'board-page-fill': fill }">
    <div class="board-shell">
      <header class="board-toolbar">
        <div class="board-toolbar-info">
          <h1 class="page-title locale-text-host">
            <Transition name="locale-text" mode="out-in">
              <span :key="titleTransitionKey" class="locale-text">{{ title }}</span>
            </Transition>
          </h1>
          <p v-if="meta" class="page-meta locale-text-host">
            <Transition name="locale-text" mode="out-in">
              <span v-if="metaTransitionKey" :key="metaTransitionKey" class="locale-text">{{ meta }}</span>
            </Transition>
          </p>
        </div>
        <div v-if="$slots.actions" class="board-toolbar-actions">
          <slot name="actions" />
        </div>
      </header>
      <div class="board-body" :class="{ 'board-body-fill': fill }">
        <slot />
      </div>
    </div>
  </div>
</template>
