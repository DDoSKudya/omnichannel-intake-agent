<script setup lang="ts">
import LocaleText from "@/components/LocaleText.vue";
import type { Channel } from "@/types/intake";
import { channelIcon } from "@/utils/icons";

defineProps<{
  channel: Channel;
}>();
</script>

<template>
  <span class="badge badge-accent badge-with-icon">
    <component :is="channelIcon(channel)" class="badge-icon" aria-hidden="true" />
    <LocaleText :k="`channels.${channel}`" inline />
  </span>
</template>
