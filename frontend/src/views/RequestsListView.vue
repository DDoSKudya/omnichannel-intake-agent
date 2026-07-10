<script setup lang="ts">
import { onMounted } from "vue";
import {
  ArrowPathIcon,
  ChevronRightIcon,
  PlusCircleIcon,
  InboxStackIcon,
} from "@heroicons/vue/24/outline";
import { RouterLink } from "vue-router";

import RequestCard from "@/components/RequestCard.vue";
import PageShell from "@/components/layout/PageShell.vue";
import LocaleSurface from "@/components/LocaleSurface.vue";
import { useI18n } from "@/composables/useI18n";
import { useRequests } from "@/composables/useRequests";

const { t } = useI18n();
const { items, loading, refreshing, refreshSpinKey, hasLoaded, error, load } = useRequests();

onMounted(() => {
  void load();
});
</script>

<template>
  <PageShell fill :title="t('requests.title')" :meta="t('requests.subtitle')">
    <template #actions>
      <LocaleSurface>
      <div class="requests-header-actions">
        <span v-if="hasLoaded && items.length" class="requests-count-pill">
          {{ t("requests.listMeta", { count: items.length }) }}
        </span>
        <button
          type="button"
          class="requests-refresh-btn"
          :aria-label="t('common.refresh')"
          :title="t('common.refresh')"
          :disabled="refreshing"
          @click="load({ manual: true })"
        >
          <ArrowPathIcon
            :key="refreshSpinKey"
            class="icon-sm requests-refresh-icon"
            :class="{ 'requests-refresh-icon-spin': refreshing }"
            aria-hidden="true"
          />
        </button>
        <RouterLink to="/intake" class="requests-launch-btn">
          <span class="requests-launch-btn-icons" aria-hidden="true">
            <PlusCircleIcon class="icon-sm" />
          </span>
          <span class="requests-launch-btn-copy">
            <span class="requests-launch-btn-title">{{ t("requests.newRequest") }}</span>
            <span class="requests-launch-btn-meta">{{ t("requests.newRequestMeta") }}</span>
          </span>
          <ChevronRightIcon class="icon-sm requests-launch-btn-chevron" aria-hidden="true" />
        </RouterLink>
      </div>
      </LocaleSurface>
    </template>

    <p v-if="error" class="alert-error">{{ error }}</p>

    <LocaleSurface>
    <div v-if="loading && !hasLoaded" class="loading-state">
      <span class="loading-spinner" aria-hidden="true" />
      <p class="page-meta">{{ t("requests.loading") }}</p>
    </div>

    <div v-else-if="!items.length" class="requests-empty-board">
      <div class="empty-state">
        <InboxStackIcon class="empty-state-icon" aria-hidden="true" />
        <p class="empty-state-title">{{ t("requests.empty") }}</p>
      </div>
    </div>

    <TransitionGroup v-else name="list" tag="div" class="request-grid">
      <RequestCard v-for="item in items" :key="item.id" :item="item" />
    </TransitionGroup>
    </LocaleSurface>
  </PageShell>
</template>
