<script setup lang="ts">
import { SparklesIcon } from "@heroicons/vue/24/outline";

import LocaleText from "@/components/LocaleText.vue";
</script>

<template>
  <span class="badge badge-accent badge-with-icon">
    <SparklesIcon class="badge-icon" aria-hidden="true" />
    <LocaleText k="badges.aiRequest" inline />
  </span>
</template>
