<script setup lang="ts">
defineProps<{
  iconClass?: string;
}>();
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="none"
    :class="iconClass"
    aria-hidden="true"
  >
    <path
      d="M7.5 8.75h9M7.5 12h5.75M8 17.25h8a2.25 2.25 0 0 0 2.25-2.25V9a2.25 2.25 0 0 0-2.25-2.25H8A2.25 2.25 0 0 0 5.75 9v6a2.25 2.25 0 0 0 2.25 2.25Z"
      stroke="currentColor"
      stroke-width="1.6"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
    <path
      d="M9.25 6.5V5.75a2.75 2.75 0 0 1 5.5 0V6.5"
      stroke="currentColor"
      stroke-width="1.6"
      stroke-linecap="round"
    />
  </svg>
</template>
