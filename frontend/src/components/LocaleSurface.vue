<script setup lang="ts">
import { useI18n } from "@/composables/useI18n";

withDefaults(
  defineProps<{
    stretch?: boolean;
    innerClass?: string;
  }>(),
  {
    stretch: false,
    innerClass: undefined,
  },
);

const { currentLocale } = useI18n();
</script>

<template>
  <div class="locale-surface" :class="{ 'locale-surface-stretch': stretch }">
    <Transition name="locale-text" mode="out-in">
      <div
        :key="currentLocale"
        class="locale-surface-inner"
        :class="[innerClass, { 'locale-surface-inner-stretch': stretch }]"
      >
        <slot />
      </div>
    </Transition>
  </div>
</template>
