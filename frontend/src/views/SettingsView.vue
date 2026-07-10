<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import {
  ArrowPathIcon,
  CloudIcon,
  CpuChipIcon,
  QueueListIcon,
  ServerStackIcon,
  SignalIcon,
} from "@heroicons/vue/24/outline";
import type { Component } from "vue";

import PageShell from "@/components/layout/PageShell.vue";
import LocaleSurface from "@/components/LocaleSurface.vue";
import { getSettings } from "@/api/settings";
import { useI18n } from "@/composables/useI18n";
import { useSettings } from "@/composables/useSettings";
import { useToast } from "@/composables/useToast";
import type { AiProvider } from "@/types/settings";
import { OPENAI_MODELS } from "@/types/settings";

const HEALTH_POLL_MS = 30_000;

const { t } = useI18n();
const toast = useToast();
const { settings, loading, saving, error, load, save } = useSettings();

const provider = ref<AiProvider>("rule_based");
const fallback = ref(true);
const openaiApiKey = ref("");
const openaiModel = ref("gpt-4o-mini");
const openaiKeyTouched = ref(false);

let healthPollTimer: ReturnType<typeof setInterval> | null = null;

const providerOptions: { value: AiProvider; icon: Component }[] = [
  { value: "rule_based", icon: QueueListIcon },
  { value: "ollama", icon: ServerStackIcon },
  { value: "openai", icon: CloudIcon },
];

const connectionItems = computed(() => {
  if (!settings.value) {
    return [];
  }
  return [
    {
      id: "ollama",
      label: t("settings.labels.ollama"),
      available: settings.value.ai.ollama_available,
      icon: ServerStackIcon,
      desc: t("settings.connectionsDesc.ollama"),
    },
    {
      id: "openai",
      label: t("settings.labels.openai"),
      available: settings.value.ai.openai_configured,
      icon: CloudIcon,
      desc: t("settings.connectionsDesc.openai"),
    },
  ];
});

const availableCount = computed(
  () => connectionItems.value.filter((item) => item.available).length,
);

const dirty = computed(() => {
  if (!settings.value) {
    return false;
  }
  return (
    provider.value !== settings.value.ai.provider ||
    fallback.value !== settings.value.ai.fallback_to_rule_based ||
    openaiModel.value !== settings.value.ai.openai_model ||
    openaiKeyTouched.value
  );
});

function syncFromSettings() {
  if (!settings.value) {
    return;
  }
  provider.value = settings.value.ai.provider;
  fallback.value = settings.value.ai.fallback_to_rule_based;
  openaiModel.value = settings.value.ai.openai_model;
  openaiApiKey.value = "";
  openaiKeyTouched.value = false;
}

async function refreshHealth() {
  if (loading.value || saving.value || dirty.value) {
    return;
  }
  try {
    settings.value = await getSettings();
  } catch {
    // keep last known status while polling
  }
}

watch(settings, syncFromSettings);

onMounted(async () => {
  await load();
  syncFromSettings();
  healthPollTimer = setInterval(() => {
    void refreshHealth();
  }, HEALTH_POLL_MS);
});

onUnmounted(() => {
  if (healthPollTimer) {
    clearInterval(healthPollTimer);
  }
});

async function submit() {
  await save({
    provider: provider.value,
    fallback_to_rule_based: fallback.value,
    openai_model: openaiModel.value,
    ...(openaiKeyTouched.value ? { openai_api_key: openaiApiKey.value } : {}),
  });
  if (!error.value) {
    openaiApiKey.value = "";
    openaiKeyTouched.value = false;
    toast.success(t("toast.settingsSaved"));
  }
}

function discardChanges() {
  syncFromSettings();
}
</script>

<template>
  <PageShell fill :title="t('settings.title')" :meta="t('settings.subtitle')">
    <template #actions>
      <Transition name="toolbar-actions">
        <div v-if="dirty && settings" class="board-toolbar-actions">
          <button type="button" class="btn-ghost" :disabled="saving" @click="discardChanges">
            {{ t("common.cancel") }}
          </button>
          <button type="submit" form="settings-form" class="btn-primary" :disabled="saving">
            <ArrowPathIcon v-if="saving" class="icon-sm" aria-hidden="true" />
            {{ saving ? t("settings.saving") : t("settings.save") }}
          </button>
        </div>
      </Transition>
    </template>
    <div v-if="loading" class="loading-state">
      <span class="loading-spinner" aria-hidden="true" />
      <p class="page-meta">{{ t("settings.loading") }}</p>
    </div>

    <p v-else-if="error" class="alert-error">{{ error }}</p>

    <form v-else-if="settings" id="settings-form" class="settings-form-shell" @submit.prevent="submit">
      <LocaleSurface stretch inner-class="settings-layout">
      <aside class="settings-panel settings-status-panel">
        <header class="settings-panel-header">
          <div class="settings-panel-head">
            <span class="settings-panel-icon settings-panel-icon-monitor">
              <SignalIcon class="icon-md" aria-hidden="true" />
            </span>
            <div>
              <p class="settings-eyebrow">{{ t("settings.connectionsEyebrow") }}</p>
              <h2 class="settings-panel-title">{{ t("settings.connectionsTitle") }}</h2>
            </div>
          </div>
        </header>

        <div class="settings-panel-body">
          <section class="settings-status-hero">
            <p class="settings-status-hero-label">{{ t("settings.connectionsSummary") }}</p>
            <p class="settings-status-hero-value">
              {{ t("settings.connectionsCount", { count: availableCount, total: connectionItems.length }) }}
            </p>
          </section>

          <ul class="settings-service-list">
            <li
              v-for="item in connectionItems"
              :key="item.id"
              class="settings-service-row"
            >
              <span
                class="settings-service-icon"
                :class="item.available ? 'settings-service-icon-ok' : 'settings-service-icon-down'"
              >
                <component :is="item.icon" aria-hidden="true" />
              </span>
              <div class="settings-service-body">
                <div class="settings-service-top">
                  <span class="settings-service-name">{{ item.label }}</span>
                  <span
                    class="settings-service-badge"
                    :class="item.available ? 'settings-service-badge-ok' : 'settings-service-badge-down'"
                  >
                    {{ item.available ? t("badges.available") : t("badges.unavailable") }}
                  </span>
                </div>
                <p class="settings-service-desc">{{ item.desc }}</p>
              </div>
            </li>
          </ul>
        </div>
      </aside>

      <section class="settings-panel settings-config-panel">
        <header class="settings-panel-header">
          <div class="settings-panel-head">
            <span class="settings-panel-icon">
              <CpuChipIcon class="icon-md" aria-hidden="true" />
            </span>
            <div>
              <p class="settings-eyebrow">{{ t("settings.configEyebrow") }}</p>
              <h2 class="settings-panel-title">{{ t("settings.configTitle") }}</h2>
            </div>
          </div>
        </header>

        <div class="settings-panel-body settings-config-body">
          <div class="settings-group settings-group-last">
            <h3 class="settings-group-title">{{ t("settings.analysisTitle") }}</h3>
            <p class="settings-group-meta">{{ t("settings.analysisMeta") }}</p>

            <div class="settings-choice-list" role="radiogroup" :aria-label="t('settings.aiProvider')">
              <label
                v-for="option in providerOptions"
                :key="option.value"
                class="settings-choice-row"
                :class="{ 'settings-choice-row-active': provider === option.value }"
              >
                <input v-model="provider" class="sr-only" type="radio" :value="option.value" />
                <span class="settings-choice-icon">
                  <component :is="option.icon" class="icon-sm" aria-hidden="true" />
                </span>
                <span class="settings-choice-copy">
                  <span class="settings-choice-title">{{ t(`settings.providers.${option.value}`) }}</span>
                  <span class="settings-choice-desc">{{ t(`settings.providersDesc.${option.value}`) }}</span>
                </span>
                <span class="settings-choice-mark" aria-hidden="true" />
              </label>
            </div>

            <label class="settings-toggle-row">
              <span class="settings-toggle-copy">
                <span class="settings-toggle-title">{{ t("settings.fallback") }}</span>
                <span class="settings-toggle-hint">{{ t("settings.fallbackHint") }}</span>
              </span>
              <span class="toggle-switch">
                <input v-model="fallback" class="toggle-input" type="checkbox" />
                <span class="toggle-track" />
                <span class="toggle-thumb" />
              </span>
            </label>

            <Transition name="panel-rise">
              <div v-if="provider === 'openai'" class="settings-openai-block">
              <h3 class="settings-group-title">{{ t("settings.labels.openai") }}</h3>
              <label class="settings-field-block" for="openai-api-key">
                <span class="settings-field-label">{{ t("settings.openaiApiKey") }}</span>
                <input
                  id="openai-api-key"
                  v-model="openaiApiKey"
                  type="password"
                  class="field field-input"
                  autocomplete="off"
                  :placeholder="t('settings.openaiApiKeyPlaceholder')"
                  @input="openaiKeyTouched = true"
                />
                <span class="settings-field-hint">{{ t("settings.openaiApiKeyHint") }}</span>
              </label>
              <label class="settings-field-block" for="openai-model">
                <span class="settings-field-label">{{ t("settings.openaiModel") }}</span>
                <select id="openai-model" v-model="openaiModel" class="field field-select">
                  <option v-for="model in OPENAI_MODELS" :key="model" :value="model">
                    {{ model }}
                  </option>
                </select>
              </label>
              </div>
            </Transition>
          </div>
        </div>
      </section>
      </LocaleSurface>
    </form>
  </PageShell>
</template>
