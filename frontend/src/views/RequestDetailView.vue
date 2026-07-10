<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import {
  CalendarDaysIcon,
  CpuChipIcon,
  TrashIcon,
} from "@heroicons/vue/24/outline";
import { useRoute, useRouter } from "vue-router";

import AttachmentsBadge from "@/components/AttachmentsBadge.vue";
import PageNavCard from "@/components/layout/PageNavCard.vue";
import ChannelBadge from "@/components/ChannelBadge.vue";
import IntakeAttachmentList from "@/components/IntakeAttachmentList.vue";
import RequestStatusBadge from "@/components/RequestStatusBadge.vue";
import RequestTypeBadge from "@/components/RequestTypeBadge.vue";
import PageShell from "@/components/layout/PageShell.vue";
import AppModal from "@/components/AppModal.vue";
import LocaleSurface from "@/components/LocaleSurface.vue";
import { formatApiError } from "@/api/client";
import { deleteRequest, getRequest, updateRequestStatus } from "@/api/requests";
import { useI18n } from "@/composables/useI18n";
import { useToast } from "@/composables/useToast";
import type { IntakeRequestDetail } from "@/types/intake";
import { listRequestDataSections } from "@/utils/intakeFields";
import { formatRequestSummary } from "@/utils/requestSummary";

const route = useRoute();
const router = useRouter();
const { t, formatDate } = useI18n();
const toast = useToast();

const request = ref<IntakeRequestDetail | null>(null);
const loading = ref(false);
const savingStatus = ref(false);
const deleting = ref(false);
const deleteModalOpen = ref(false);
const error = ref<string | null>(null);

const requestDataSections = computed(() => {
  if (!request.value) {
    return [];
  }
  return listRequestDataSections(request.value.details, t);
});

const hasRequestData = computed(() => requestDataSections.value.length > 0);

const pageMeta = computed(() => {
  if (!request.value) {
    return undefined;
  }
  return formatDate(request.value.created_at);
});

const hasAttachments = computed(
  () => (request.value?.attachments?.length ?? 0) > 0,
);

const showSummary = computed(() => !hasRequestData.value);

const summaryText = computed(() => {
  if (!request.value) {
    return "";
  }
  return formatRequestSummary(request.value.summary, t, request.value.details);
});

const providerLabel = computed(() => {
  if (!request.value) {
    return "";
  }
  const key = `settings.providers.${request.value.analysis_provider}`;
  const translated = t(key);
  return translated === key ? request.value.analysis_provider : translated;
});

async function load() {
  const requestId = route.params.id;
  if (typeof requestId !== "string") {
    error.value = t("common.invalidRequestId");
    return;
  }

  loading.value = true;
  error.value = null;
  try {
    request.value = await getRequest(requestId);
  } catch (err) {
    error.value = formatApiError(err);
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  void load();
});

async function setStatus(status: "open" | "completed") {
  if (!request.value || request.value.status === status) {
    return;
  }
  savingStatus.value = true;
  error.value = null;
  try {
    request.value = await updateRequestStatus(request.value.id, status);
    toast.success(t("toast.statusUpdated"));
  } catch (err) {
    error.value = formatApiError(err);
  } finally {
    savingStatus.value = false;
  }
}

function openDeleteModal() {
  if (!request.value || request.value.status !== "completed") {
    return;
  }
  deleteModalOpen.value = true;
}

function closeDeleteModal() {
  if (!deleting.value) {
    deleteModalOpen.value = false;
  }
}

async function removeRequest() {
  if (!request.value || request.value.status !== "completed") {
    return;
  }
  deleting.value = true;
  error.value = null;
  try {
    await deleteRequest(request.value.id);
    deleteModalOpen.value = false;
    toast.success(t("toast.requestDeleted"));
    await router.push("/");
  } catch (err) {
    error.value = formatApiError(err);
  } finally {
    deleting.value = false;
  }
}
</script>

<template>
  <PageShell fill :title="t('detail.title')" :meta="pageMeta">
    <template #actions>
      <LocaleSurface v-if="request">
        <div class="request-detail-actions">
        <button
          v-if="request.status === 'open'"
          type="button"
          class="btn-primary"
          :disabled="savingStatus || deleting"
          @click="setStatus('completed')"
        >
          {{ t("detail.markCompleted") }}
        </button>
        <button
          v-if="request.status === 'completed'"
          type="button"
          class="page-nav-card page-danger-card"
          :disabled="deleting || savingStatus"
          @click="openDeleteModal"
        >
          <span class="page-nav-card-icon page-danger-card-icon" aria-hidden="true">
            <TrashIcon class="icon-sm" />
          </span>
          <span class="page-nav-card-copy">
            <span class="page-nav-card-title">{{ t("detail.delete") }}</span>
          </span>
        </button>
        <PageNavCard to="/" :title="t('common.backToList')" />
        </div>
      </LocaleSurface>
      <PageNavCard v-else to="/" :title="t('common.backToList')" />
    </template>

    <div v-if="loading" class="loading-state">
      <span class="loading-spinner" aria-hidden="true" />
      <p class="page-meta">{{ t("common.loading") }}</p>
    </div>

    <p v-else-if="error" class="alert-error">{{ error }}</p>

    <article v-else-if="request" class="request-detail-board">
      <LocaleSurface stretch inner-class="request-detail-locale-surface">
      <header class="request-detail-meta">
        <dl class="request-detail-meta-grid">
          <div>
            <dt>{{ t("detail.status") }}</dt>
            <dd><RequestStatusBadge :status="request.status" /></dd>
          </div>
          <div>
            <dt>{{ t("result.channel") }}</dt>
            <dd><ChannelBadge :channel="request.channel" /></dd>
          </div>
          <div>
            <dt>{{ t("result.type") }}</dt>
            <dd><RequestTypeBadge :request-type="request.request_type" /></dd>
          </div>
          <div>
            <dt>{{ t("result.provider") }}</dt>
            <dd class="request-detail-meta-provider">
              <CpuChipIcon class="icon-sm" aria-hidden="true" />
              {{ providerLabel }}
            </dd>
          </div>
          <div class="request-detail-meta-date">
            <dt>{{ t("detail.createdLabel") }}</dt>
            <dd>
              <CalendarDaysIcon class="icon-sm" aria-hidden="true" />
              {{ formatDate(request.created_at) }}
            </dd>
          </div>
          <div class="request-detail-meta-id">
            <dt>{{ t("detail.requestId") }}</dt>
            <dd><code>{{ request.id }}</code></dd>
          </div>
        </dl>
      </header>

      <div class="request-detail-body">
        <section class="request-detail-main">
          <section v-if="hasRequestData" class="request-detail-block">
            <h2 class="request-detail-section-title">{{ t("detail.requestData") }}</h2>

            <div
              v-for="section in requestDataSections"
              :key="section.sectionKey"
              class="request-detail-form-section"
            >
              <h3 class="request-detail-form-section-title">{{ section.title }}</h3>
              <dl class="request-detail-facts request-detail-facts-list">
                <div
                  v-for="field in section.fields"
                  :key="field.key"
                  :class="{ 'request-detail-field-required': field.required }"
                >
                  <dt>
                    {{ field.label }}
                    <span v-if="field.required" class="field-required">*</span>
                  </dt>
                  <dd>{{ field.value }}</dd>
                </div>
              </dl>
            </div>
          </section>

          <section v-if="showSummary" class="request-detail-block">
            <h2 class="request-detail-section-title">{{ t("detail.summary") }}</h2>
            <p class="request-detail-summary">{{ summaryText }}</p>
          </section>
        </section>

        <aside class="request-detail-aside">
          <section class="request-detail-block request-detail-attachments-panel">
            <div class="request-detail-aside-head">
              <h2 class="request-detail-section-title">{{ t("attachments.title") }}</h2>
              <AttachmentsBadge v-if="hasAttachments" :count="request.attachments.length" />
            </div>

            <IntakeAttachmentList
              v-if="hasAttachments"
              variant="sidebar"
              :attachments="request.attachments"
            />
            <p v-else class="request-detail-empty-files">{{ t("detail.noAttachments") }}</p>
          </section>
        </aside>
      </div>
      </LocaleSurface>
    </article>

    <AppModal
      :open="deleteModalOpen"
      :title="t('detail.deleteModalTitle')"
      @close="closeDeleteModal"
    >
      <LocaleSurface>
      <p class="confirm-modal-text">{{ t("detail.deleteModalBody") }}</p>
      </LocaleSurface>
      <template #footer>
        <LocaleSurface>
          <div class="modal-actions">
            <button type="button" class="btn-danger" :disabled="deleting" @click="removeRequest">
              <TrashIcon class="icon-sm" aria-hidden="true" />
              {{ deleting ? t("detail.deleting") : t("detail.delete") }}
            </button>
          </div>
        </LocaleSurface>
      </template>
    </AppModal>
  </PageShell>
</template>
