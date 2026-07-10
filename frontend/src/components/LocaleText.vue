<script setup lang="ts">
import { computed } from "vue";

import { useI18n } from "@/composables/useI18n";

const props = withDefaults(
  defineProps<{
    k?: string;
    tag?: string;
    inline?: boolean;
  }>(),
  {
    tag: "span",
    inline: false,
  },
);

const { t, currentLocale } = useI18n();

const text = computed(() => (props.k ? t(props.k) : ""));
const transitionKey = computed(() => `${currentLocale.value}:${props.k ?? "slot"}`);
</script>

<template>
  <component
    :is="tag"
    class="locale-text-host"
    :class="{ 'locale-text-host-inline': inline }"
  >
    <Transition name="locale-text" mode="out-in">
      <span v-if="k" :key="transitionKey" class="locale-text">{{ text }}</span>
      <span v-else :key="transitionKey" class="locale-text"><slot /></span>
    </Transition>
  </component>
</template>
