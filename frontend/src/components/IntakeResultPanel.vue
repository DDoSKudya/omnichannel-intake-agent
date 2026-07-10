<script setup lang="ts">
import { computed } from "vue";
import { ArrowRightIcon } from "@heroicons/vue/24/outline";
import { RouterLink } from "vue-router";

import { useI18n } from "@/composables/useI18n";
import LocaleSurface from "@/components/LocaleSurface.vue";
import type { IntakeResult } from "@/types/intake";
import { listIntakeDetailFields } from "@/utils/intakeFields";
import { formatRequestSummary } from "@/utils/requestSummary";
import { channelIcon } from "@/utils/icons";

const props = withDefaults(
  defineProps<{
    result: IntakeResult;
    variant?: "default" | "modal";
  }>(),
  { variant: "default" },
);

const { t } = useI18n();

const extractedFields = computed(() => listIntakeDetailFields(props.result.details, t));
const summaryText = computed(() =>
  formatRequestSummary(props.result.summary, t, props.result.details),
);
const isConfirmed = computed(() => Boolean(props.result.id));
const requestTypeLabel = computed(() => {
  const key = `requestTypes.${props.result.request_type.toLowerCase()}`;
  const translated = t(key);
  return translated === key ? props.result.request_type : translated;
});

const providerLabel = computed(() => {
  const key = `settings.providers.${props.result.analysis_provider}`;
  const translated = t(key);
  return translated === key ? props.result.analysis_provider : translated;
});
</script>

<template>
  <section class="result-panel" :class="{ 'result-panel-modal': variant === 'modal' }">
    <LocaleSurface>
    <h3 v-if="variant !== 'modal'" class="result-panel-title">{{ t("result.title") }}</h3>
    <dl class="result-grid">
      <div>
        <dt class="result-item-label">{{ t("result.type") }}</dt>
        <dd class="result-item-value">{{ requestTypeLabel }}</dd>
      </div>
      <div>
        <dt class="result-item-label">{{ t("result.provider") }}</dt>
        <dd class="result-item-value">{{ providerLabel }}</dd>
      </div>
      <div>
        <dt class="result-item-label">{{ t("result.channel") }}</dt>
        <dd class="result-item-value result-item-with-icon">
          <component :is="channelIcon(result.channel)" class="icon-sm" aria-hidden="true" />
          {{ t(`channels.${result.channel}`) }}
        </dd>
      </div>
    </dl>

    <dl v-if="extractedFields.length" class="result-facts">
      <div v-for="field in extractedFields" :key="field.label">
        <dt>{{ field.label }}</dt>
        <dd>{{ field.value }}</dd>
      </div>
    </dl>
    <p v-else class="result-summary">{{ summaryText }}</p>

    <RouterLink v-if="isConfirmed" :to="`/requests/${result.id}`" class="result-link">
      {{ t("common.viewDetail") }}
      <ArrowRightIcon class="icon-sm" aria-hidden="true" />
    </RouterLink>
    </LocaleSurface>
  </section>
</template>
