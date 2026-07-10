<script setup lang="ts">
import { computed } from "vue";

import LocaleText from "@/components/LocaleText.vue";
import { useI18n } from "@/composables/useI18n";
import { requestTypeIcon } from "@/utils/icons";

const props = defineProps<{
  requestType: string;
}>();

const { t } = useI18n();

const label = computed(() => {
  const key = `requestTypes.${props.requestType.toLowerCase()}`;
  const translated = t(key);
  return translated === key ? props.requestType : translated;
});
</script>

<template>
  <span class="badge badge-neutral badge-with-icon">
    <component :is="requestTypeIcon(requestType)" class="badge-icon" aria-hidden="true" />
    <LocaleText inline>{{ label }}</LocaleText>
  </span>
</template>
