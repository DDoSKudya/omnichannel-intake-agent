<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import {
  ChevronDownIcon,
  DocumentTextIcon,
  PaperAirplaneIcon,
  PaperClipIcon,
} from "@heroicons/vue/24/outline";

import IntakeDraftAttachments, {
  type DraftAttachment,
} from "@/components/intake/IntakeDraftAttachments.vue";
import IntakeResultPanel from "@/components/IntakeResultPanel.vue";
import AppModal from "@/components/AppModal.vue";
import LocaleSurface from "@/components/LocaleSurface.vue";
import { formatApiError } from "@/api/client";
import { createTextIntake, previewTextIntake } from "@/api/requests";
import { useI18n } from "@/composables/useI18n";
import type {
  ContactMethod,
  IntakePreview,
  IntakeRequestDetail,
  IntakeUrgency,
  TextIntakeCreate,
} from "@/types/intake";

const props = defineProps<{
  active?: boolean;
  showHeaderIcon?: boolean;
}>();

const { t, currentLocale } = useI18n();

const customerName = ref("");
const companyName = ref("");
const cityOrRegion = ref("");
const contact = ref("");
const preferredContactMethod = ref<ContactMethod | "">("");
const callbackTime = ref("");
const accountOrOrderId = ref("");
const productOrService = ref("");
const urgency = ref<IntakeUrgency | "">("");
const issueStartedWhen = ref("");
const issueDescription = ref("");
const notes = ref("");

const loading = ref(false);
const confirming = ref(false);
const error = ref<string | null>(null);
const preview = ref<IntakePreview | null>(null);
const result = ref<IntakeRequestDetail | null>(null);
const pendingPayload = ref<TextIntakeCreate | null>(null);
const attachments = ref<DraftAttachment[]>([]);
const fileInputRef = ref<HTMLInputElement | null>(null);

const contactMethodOptions: ContactMethod[] = ["phone", "email", "messenger", "any"];
const urgencyOptions: IntakeUrgency[] = ["normal", "urgent"];

const canSubmit = computed(
  () =>
    !loading.value &&
    !confirming.value &&
    customerName.value.trim().length > 0 &&
    contact.value.trim().length > 0 &&
    issueDescription.value.trim().length > 0,
);

const modalResult = computed(() => result.value ?? preview.value);
const resultModalOpen = computed({
  get: () => preview.value !== null || result.value !== null,
  set: (open: boolean) => {
    if (!open) {
      closeResultModal();
    }
  },
});
const isPreview = computed(() => preview.value !== null && result.value === null);

watch(
  () => props.active,
  (isActive) => {
    if (isActive) {
      resetForm();
    }
  },
  { immediate: true },
);

watch(currentLocale, () => {
  if (props.active) {
    resetForm();
  }
});

onBeforeUnmount(() => {
  clearAttachments();
});

function resetForm() {
  clearFormFields();
  preview.value = null;
  result.value = null;
  pendingPayload.value = null;
  error.value = null;
}

function clearFormFields() {
  customerName.value = "";
  companyName.value = "";
  cityOrRegion.value = "";
  contact.value = "";
  preferredContactMethod.value = "";
  callbackTime.value = "";
  accountOrOrderId.value = "";
  productOrService.value = "";
  urgency.value = "";
  issueStartedWhen.value = "";
  issueDescription.value = "";
  notes.value = "";
  clearAttachments();
}

function clearAttachments() {
  for (const item of attachments.value) {
    if (item.previewUrl) {
      URL.revokeObjectURL(item.previewUrl);
    }
  }
  attachments.value = [];
}

function openFilePicker() {
  fileInputRef.value?.click();
}

function onFilesSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = input.files;
  if (!files?.length) {
    return;
  }

  for (const file of Array.from(files)) {
    const isImage = file.type.startsWith("image/");
    attachments.value.push({
      id: `${file.name}-${file.size}-${file.lastModified}`,
      file,
      previewUrl: isImage ? URL.createObjectURL(file) : null,
    });
  }

  input.value = "";
  preview.value = null;
  result.value = null;
  error.value = null;
}

function removeAttachment(id: string) {
  attachments.value = attachments.value.filter((item) => item.id !== id);
}

function buildPayload(): TextIntakeCreate {
  return {
    customer_name: customerName.value.trim(),
    company_name: companyName.value.trim() || undefined,
    city_or_region: cityOrRegion.value.trim() || undefined,
    contact: contact.value.trim(),
    preferred_contact_method: preferredContactMethod.value || undefined,
    callback_time: callbackTime.value.trim() || undefined,
    account_or_order_id: accountOrOrderId.value.trim() || undefined,
    product_or_service: productOrService.value.trim() || undefined,
    urgency: urgency.value || undefined,
    issue_started_when: issueStartedWhen.value.trim() || undefined,
    issue_description: issueDescription.value.trim(),
    notes: notes.value.trim() || undefined,
    locale: currentLocale.value,
    files: attachments.value.map((item) => item.file),
  };
}

async function submit() {
  if (!canSubmit.value) {
    return;
  }

  loading.value = true;
  error.value = null;
  preview.value = null;
  result.value = null;

  const payload = buildPayload();
  pendingPayload.value = payload;

  try {
    preview.value = await previewTextIntake(payload);
  } catch (err) {
    pendingPayload.value = null;
    error.value = formatApiError(err);
  } finally {
    loading.value = false;
  }
}

async function confirmIntake() {
  if (!pendingPayload.value || confirming.value) {
    return;
  }

  confirming.value = true;
  error.value = null;

  try {
    result.value = await createTextIntake(pendingPayload.value);
    preview.value = null;
    pendingPayload.value = null;
    clearFormFields();
  } catch (err) {
    error.value = formatApiError(err);
  } finally {
    confirming.value = false;
  }
}

function closeResultModal() {
  if (result.value) {
    preview.value = null;
    result.value = null;
    return;
  }
  preview.value = null;
  pendingPayload.value = null;
}
</script>

<template>
  <div class="intake-panel">
    <form class="form-panel intake-embedded-form" @submit.prevent="submit">
      <LocaleSurface stretch inner-class="intake-form-locale-surface">
      <header class="form-panel-header">
        <div class="intake-panel-heading">
          <span class="intake-channel-badge">{{ t("intake.textTab") }}</span>
          <h2 class="form-panel-title">{{ t("textIntake.formTitle") }}</h2>
          <p class="form-panel-meta">{{ t("textIntake.formMeta") }}</p>
        </div>
        <DocumentTextIcon
          v-if="showHeaderIcon !== false"
          class="intake-panel-icon"
          aria-hidden="true"
        />
      </header>

      <div class="form-panel-body intake-text-body">
        <div class="intake-form-sections">
        <section class="intake-form-section">
          <h3 class="intake-form-section-title">{{ t("textIntake.sections.client") }}</h3>
          <div class="intake-form-grid">
            <label class="intake-field-block" for="intake-customer-name">
              <span class="form-label">
                {{ t("textIntake.customerNameLabel") }}
                <span class="field-required" :title="t('textIntake.requiredMark')">*</span>
              </span>
              <input
                id="intake-customer-name"
                v-model="customerName"
                class="field"
                type="text"
                autocomplete="name"
                :placeholder="t('textIntake.customerNamePlaceholder')"
                :disabled="loading"
                required
              />
            </label>

            <label class="intake-field-block" for="intake-company">
              <span class="form-label">{{ t("textIntake.companyNameLabel") }}</span>
              <input
                id="intake-company"
                v-model="companyName"
                class="field"
                type="text"
                autocomplete="organization"
                :placeholder="t('textIntake.companyNamePlaceholder')"
                :disabled="loading"
              />
            </label>

            <label class="intake-field-block intake-field-span-2" for="intake-city">
              <span class="form-label">{{ t("textIntake.cityOrRegionLabel") }}</span>
              <input
                id="intake-city"
                v-model="cityOrRegion"
                class="field"
                type="text"
                :placeholder="t('textIntake.cityOrRegionPlaceholder')"
                :disabled="loading"
              />
            </label>
          </div>
        </section>

        <section class="intake-form-section">
          <h3 class="intake-form-section-title">{{ t("textIntake.sections.contact") }}</h3>
          <div class="intake-form-grid">
            <label class="intake-field-block" for="intake-contact">
              <span class="form-label">
                {{ t("textIntake.contactLabel") }}
                <span class="field-required" :title="t('textIntake.requiredMark')">*</span>
              </span>
              <input
                id="intake-contact"
                v-model="contact"
                class="field"
                type="text"
                autocomplete="tel"
                :placeholder="t('textIntake.contactPlaceholder')"
                :disabled="loading"
                required
              />
            </label>

            <label
              class="intake-field-block intake-field-selectable"
              :class="{ 'intake-field-has-value': preferredContactMethod }"
              for="intake-contact-method"
            >
              <span class="form-label intake-field-selectable-label">
                {{ t("textIntake.preferredContactMethodLabel") }}
                <ChevronDownIcon class="intake-field-select-mark" aria-hidden="true" />
              </span>
              <div class="intake-select-shell">
                <select
                  id="intake-contact-method"
                  v-model="preferredContactMethod"
                  class="field field-select intake-select-field"
                  :disabled="loading"
                >
                  <option value="">{{ t("textIntake.contactMethodPlaceholder") }}</option>
                  <option v-for="option in contactMethodOptions" :key="option" :value="option">
                    {{ t(`textIntake.contactMethodOptions.${option}`) }}
                  </option>
                </select>
              </div>
            </label>

            <label class="intake-field-block intake-field-span-2" for="intake-callback">
              <span class="form-label">{{ t("textIntake.callbackLabel") }}</span>
              <input
                id="intake-callback"
                v-model="callbackTime"
                class="field"
                type="text"
                :placeholder="t('textIntake.callbackPlaceholder')"
                :disabled="loading"
              />
            </label>
          </div>
        </section>

        <section class="intake-form-section intake-form-section-issue">
          <h3 class="intake-form-section-title">{{ t("textIntake.sections.issue") }}</h3>
          <div class="intake-form-grid">
            <label class="intake-field-block" for="intake-product">
              <span class="form-label">{{ t("textIntake.productOrServiceLabel") }}</span>
              <input
                id="intake-product"
                v-model="productOrService"
                class="field"
                type="text"
                :placeholder="t('textIntake.productOrServicePlaceholder')"
                :disabled="loading"
              />
            </label>

            <label
              class="intake-field-block intake-field-selectable"
              :class="{ 'intake-field-has-value': urgency }"
              for="intake-urgency"
            >
              <span class="form-label intake-field-selectable-label">
                {{ t("textIntake.urgencyLabel") }}
                <ChevronDownIcon class="intake-field-select-mark" aria-hidden="true" />
              </span>
              <div class="intake-select-shell">
                <select
                  id="intake-urgency"
                  v-model="urgency"
                  class="field field-select intake-select-field"
                  :disabled="loading"
                >
                  <option value="">{{ t("textIntake.urgencyPlaceholder") }}</option>
                  <option v-for="option in urgencyOptions" :key="option" :value="option">
                    {{ t(`textIntake.urgencyOptions.${option}`) }}
                  </option>
                </select>
              </div>
            </label>

            <label class="intake-field-block intake-field-span-2" for="intake-started-when">
              <span class="form-label">{{ t("textIntake.issueStartedWhenLabel") }}</span>
              <input
                id="intake-started-when"
                v-model="issueStartedWhen"
                class="field"
                type="text"
                :placeholder="t('textIntake.issueStartedWhenPlaceholder')"
                :disabled="loading"
              />
            </label>
          </div>

          <label class="intake-field-block" for="intake-issue">
            <span class="form-label">
              {{ t("textIntake.issueLabel") }}
              <span class="field-required" :title="t('textIntake.requiredMark')">*</span>
            </span>
            <span class="form-hint">{{ t("textIntake.issueHint") }}</span>
            <textarea
              id="intake-issue"
              v-model="issueDescription"
              class="field-textarea intake-message-field"
              :placeholder="t('textIntake.issuePlaceholder')"
              :disabled="loading"
              required
            />
          </label>
        </section>

        <section class="intake-form-section intake-form-section-context">
          <h3 class="intake-form-section-title">{{ t("textIntake.sections.context") }}</h3>
          <div class="intake-form-grid">
            <label class="intake-field-block intake-field-span-2" for="intake-account">
              <span class="form-label">{{ t("textIntake.accountOrOrderIdLabel") }}</span>
              <input
                id="intake-account"
                v-model="accountOrOrderId"
                class="field"
                type="text"
                :placeholder="t('textIntake.accountOrOrderIdPlaceholder')"
                :disabled="loading"
              />
            </label>

            <label class="intake-field-block intake-field-span-2" for="intake-notes">
              <span class="form-label">{{ t("textIntake.notesLabel") }}</span>
              <input
                id="intake-notes"
                v-model="notes"
                class="field"
                type="text"
                :placeholder="t('textIntake.notesPlaceholder')"
                :disabled="loading"
              />
            </label>
          </div>
        </section>
        </div>
      </div>

      <footer class="form-panel-footer intake-text-footer">
        <div class="intake-text-footer-bar">
          <div class="intake-footer-attachments-zone">
            <span
              v-if="attachments.length"
              class="intake-attachment-count"
              :title="t('textIntake.attachmentCount', { count: attachments.length })"
            >
              {{ attachments.length }}
            </span>
            <div
              v-if="attachments.length"
              v-wheel-scroll
              class="intake-attachment-scroll intake-text-footer-scroll"
            >
              <IntakeDraftAttachments
                inline
                :items="attachments"
                @remove="removeAttachment"
              />
            </div>
          </div>

          <div class="intake-footer-right">
            <input
              ref="fileInputRef"
              type="file"
              class="sr-only"
              multiple
              accept="image/*,.pdf,.doc,.docx,.txt,.xlsx,.xls"
              @change="onFilesSelected"
            />
            <button
              type="button"
              class="intake-icon-btn intake-action-btn"
              :aria-label="t('textIntake.attachFiles')"
              :title="t('textIntake.attachFiles')"
              :disabled="loading"
              @click="openFilePicker"
            >
              <PaperClipIcon class="icon-sm" aria-hidden="true" />
            </button>
            <button
              type="submit"
              class="btn-primary intake-action-btn intake-footer-submit"
              :disabled="!canSubmit"
              :title="loading ? t('textIntake.processing') : t('textIntake.submit')"
              :aria-label="loading ? t('textIntake.processing') : t('textIntake.submit')"
            >
              <PaperAirplaneIcon class="icon-sm" aria-hidden="true" />
              <span class="intake-send-label">
                {{ loading ? t("textIntake.processing") : t("textIntake.submit") }}
              </span>
            </button>
          </div>
        </div>
      </footer>
      </LocaleSurface>
    </form>

    <p v-if="error" class="alert-error intake-panel-alert">{{ error }}</p>

    <AppModal
      :open="resultModalOpen"
      :title="isPreview ? t('result.previewTitle') : t('result.title')"
      @close="closeResultModal"
    >
      <IntakeResultPanel v-if="modalResult" :result="modalResult" variant="modal" />
      <template v-if="isPreview" #footer>
        <LocaleSurface>
        <div class="modal-actions">
          <button type="button" class="btn-primary" :disabled="confirming" @click="confirmIntake">
            {{ confirming ? t("result.confirming") : t("result.confirm") }}
          </button>
        </div>
        </LocaleSurface>
      </template>
    </AppModal>
  </div>
</template>
