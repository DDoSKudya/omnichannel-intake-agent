<script setup lang="ts">
import { ChevronLeftIcon } from "@heroicons/vue/24/outline";
import { RouterLink } from "vue-router";

defineProps<{
  to: string;
  title: string;
  meta?: string;
}>();
</script>

<template>
  <RouterLink :to="to" class="page-nav-card">
    <span class="page-nav-card-icon" aria-hidden="true">
      <ChevronLeftIcon class="icon-sm" />
    </span>
    <span class="page-nav-card-copy">
      <span class="page-nav-card-title">{{ title }}</span>
      <span v-if="meta" class="page-nav-card-meta">{{ meta }}</span>
    </span>
  </RouterLink>
</template>
