<script setup lang="ts">
import { computed } from "vue";
import { ChevronRightIcon } from "@heroicons/vue/24/outline";
import { RouterLink } from "vue-router";

import RequestStatusBadge from "@/components/RequestStatusBadge.vue";
import AttachmentsBadge from "@/components/AttachmentsBadge.vue";
import AiRequestBadge from "@/components/AiRequestBadge.vue";
import RequestTypeBadge from "@/components/RequestTypeBadge.vue";
import LocaleText from "@/components/LocaleText.vue";
import { useI18n } from "@/composables/useI18n";
import type { IntakeRequestListItem } from "@/types/intake";
import { channelIcon } from "@/utils/icons";
import { formatRequestSummary } from "@/utils/requestSummary";

const props = defineProps<{
  item: IntakeRequestListItem;
}>();

const { formatDate, t } = useI18n();

const summaryText = computed(() =>
  formatRequestSummary(props.item.summary, t, props.item.details),
);
</script>

<template>
  <RouterLink
    :to="`/requests/${item.id}`"
    class="request-card"
    :class="`request-card-${item.channel}`"
  >
    <div class="request-card-accent" aria-hidden="true">
      <component :is="channelIcon(item.channel)" class="request-card-accent-icon" />
    </div>

    <div class="request-card-body">
      <div class="request-card-top">
        <RequestStatusBadge :status="item.status" />
        <AiRequestBadge v-if="item.channel === 'voice'" />
        <RequestTypeBadge :request-type="item.request_type" />
        <AttachmentsBadge v-if="item.attachment_count > 0" :count="item.attachment_count" />
      </div>
      <p class="request-card-summary">{{ summaryText }}</p>
      <div class="request-card-footer">
        <p class="request-card-meta">{{ formatDate(item.created_at) }}</p>
        <span class="request-card-open">
          <LocaleText k="requests.open" inline />
          <ChevronRightIcon class="icon-sm" aria-hidden="true" />
        </span>
      </div>
    </div>
  </RouterLink>
</template>
