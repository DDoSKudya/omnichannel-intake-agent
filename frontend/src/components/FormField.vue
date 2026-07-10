<script setup lang="ts">
defineProps<{
  label: string;
  hint?: string;
  forId?: string;
}>();
</script>

<template>
  <div class="form-field">
    <label v-if="forId" :for="forId" class="form-label">{{ label }}</label>
    <span v-else class="form-label">{{ label }}</span>
    <p v-if="hint" class="form-hint">{{ hint }}</p>
    <slot />
  </div>
</template>
