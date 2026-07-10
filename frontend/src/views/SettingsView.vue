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
import { getSettings, testAiAnalysis } from "@/api/settings";
import { formatApiError } from "@/api/client";
import { useI18n } from "@/composables/useI18n";
import { useSettings } from "@/composables/useSettings";
import { useToast } from "@/composables/useToast";
import type { AiProvider } from "@/types/settings";

const HEALTH_POLL_MS = 5_000;

const { t } = useI18n();
const toast = useToast();
const { settings, loading, saving, loadError, saveError, clearSaveError, load, save } = useSettings();

const provider = ref<AiProvider>("rule_based");
const fallback = ref(true);
const openaiApiKey = ref("");
const openaiBaseUrl = ref("https://api.openai.com");
const openaiModel = ref("gpt-4o-mini");
const openaiKeyTouched = ref(false);
const testingAi = ref(false);
const testAiMessage = ref<string | null>(null);

let healthPollTimer: ReturnType<typeof setInterval> | null = null;

const providerOptions: { value: AiProvider; icon: Component }[] = [
  { value: "rule_based", icon: QueueListIcon },
  { value: "ollama", icon: ServerStackIcon },
  { value: "openai", icon: CloudIcon },
];

type ConnectionStatus = "ok" | "down" | "idle" | "loading";

type ConnectionItem = {
  id: "ollama" | "openai";
  label: string;
  status: ConnectionStatus;
  badgeKey: string;
  icon: Component;
  desc: string;
};

function localizeProviderError(error: string | null): string | null {
  if (!error) {
    return null;
  }
  const known: Record<string, string> = {
    "api key is invalid or expired": t("settings.providerErrors.apiInvalidKey"),
    "api quota exceeded or rate limited": t("settings.providerErrors.apiQuota"),
    "api is unreachable": t("settings.providerErrors.apiUnreachable"),
    "openai api key is invalid or expired": t("settings.providerErrors.apiInvalidKey"),
    "openai quota exceeded or rate limited": t("settings.providerErrors.apiQuota"),
    "openai is unreachable": t("settings.providerErrors.apiUnreachable"),
    "ollama is not reachable": t("settings.providerErrors.ollamaUnreachable"),
  };
  return known[error] ?? error;
}

const connectionItems = computed((): ConnectionItem[] => {
  if (!settings.value) {
    return [];
  }
  const ai = settings.value.ai;
  const items: ConnectionItem[] = [
    {
      id: "ollama",
      label: t("settings.labels.ollama"),
      status: !ai.ollama_available
        ? "down"
        : ai.ollama_model_loaded
          ? "ok"
          : ai.provider === "ollama" && ai.ollama_available
            ? "loading"
            : "ok",
      badgeKey:
        !ai.ollama_available
          ? "badges.notWorking"
          : ai.ollama_model_loaded
            ? "badges.modelLoaded"
            : ai.provider === "ollama" && ai.ollama_available
              ? "badges.modelLoading"
              : "badges.available",
      icon: ServerStackIcon,
      desc: !ai.ollama_available
        ? localizeProviderError(ai.ollama_error) ?? t("settings.connectionsDesc.ollama")
        : ai.ollama_model_loaded
          ? t("settings.connectionsDesc.ollamaLoaded")
          : ai.provider === "ollama"
            ? t("settings.connectionsDesc.ollamaLoading")
            : t("settings.connectionsDesc.ollama"),
    },
    {
      id: "openai",
      label: t("settings.labels.openai"),
      status: !ai.openai_configured ? "idle" : ai.openai_available ? "ok" : "down",
      badgeKey: !ai.openai_configured
        ? "badges.notConfigured"
        : ai.openai_available
          ? "badges.available"
          : "badges.notWorking",
      icon: CloudIcon,
      desc: !ai.openai_configured
        ? t("settings.connectionsDesc.openaiNotConfigured")
        : localizeProviderError(ai.openai_error) ?? t("settings.connectionsDesc.openai"),
    },
  ];
  return items;
});

const availableCount = computed(
  () => connectionItems.value.filter((item) => item.status === "ok" || item.status === "loading").length,
);

const dirty = computed(() => {
  if (!settings.value) {
    return false;
  }
  return (
    provider.value !== settings.value.ai.provider ||
    fallback.value !== settings.value.ai.fallback_to_rule_based ||
    openaiBaseUrl.value !== settings.value.ai.openai_base_url ||
    openaiModel.value !== settings.value.ai.openai_model ||
    openaiKeyTouched.value
  );
});

const canTestOpenAi = computed(
  () =>
    settings.value?.ai.provider === "openai" &&
    settings.value.ai.openai_configured &&
    !openaiKeyTouched.value &&
    !dirty.value,
);

function syncFromSettings() {
  if (!settings.value) {
    return;
  }
  provider.value = settings.value.ai.provider;
  fallback.value = settings.value.ai.fallback_to_rule_based;
  openaiBaseUrl.value = settings.value.ai.openai_base_url;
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

function isProviderConfigError(message: string): boolean {
  const lowered = message.toLowerCase();
  return (
    lowered.includes("openai provider requires") ||
    lowered.includes("ollama is not available")
  );
}

function buildSavePatch(targetProvider: AiProvider) {
  return {
    provider: targetProvider,
    fallback_to_rule_based: fallback.value,
    openai_base_url: openaiBaseUrl.value,
    openai_model: openaiModel.value,
    ...(openaiKeyTouched.value ? { openai_api_key: openaiApiKey.value } : {}),
  };
}

async function fallbackToRuleBased(reason: string) {
  provider.value = "rule_based";
  const saved = await save(buildSavePatch("rule_based"));
  if (saved) {
    saveError.value = reason;
    openaiApiKey.value = "";
    openaiKeyTouched.value = false;
    await load();
    toast.success(t("toast.providerFallbackRuleBased"));
  }
}

async function submit() {
  if (!settings.value) {
    return;
  }
  const previousProvider = settings.value.ai.provider;

  if (
    provider.value === "openai" &&
    !settings.value.ai.openai_configured &&
    !openaiKeyTouched.value
  ) {
    await fallbackToRuleBased(t("settings.errors.openaiKeyRequired"));
    return;
  }

  if (provider.value === "ollama" && !settings.value.ai.ollama_available) {
    await fallbackToRuleBased(t("settings.errors.ollamaUnavailable"));
    return;
  }

  const saved = await save(buildSavePatch(provider.value));
  if (!saved && saveError.value && isProviderConfigError(saveError.value)) {
    await fallbackToRuleBased(saveError.value);
    return;
  }

  if (saved) {
    openaiApiKey.value = "";
    openaiKeyTouched.value = false;
    await load();
    if (provider.value === "ollama" && previousProvider !== "ollama") {
      toast.success(t("toast.ollamaProviderOn"));
    } else if (previousProvider === "ollama" && provider.value !== "ollama") {
      toast.success(t("toast.ollamaProviderOff"));
    } else {
      toast.success(t("toast.settingsSaved"));
    }
  }
}

function discardChanges() {
  clearSaveError();
  syncFromSettings();
}

watch(provider, () => {
  clearSaveError();
  testAiMessage.value = null;
});

async function testOpenAiConnection() {
  if (!canTestOpenAi.value || testingAi.value) {
    return;
  }
  testingAi.value = true;
  testAiMessage.value = null;
  clearSaveError();
  try {
    const result = await testAiAnalysis();
    testAiMessage.value = t("settings.testAiSuccess", {
      type: result.request_type,
      summary: result.summary,
    });
    toast.success(t("settings.testAiOk"));
    await load();
  } catch (err) {
    saveError.value = formatApiError(err);
  } finally {
    testingAi.value = false;
  }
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
            <ArrowPathIcon v-if="saving" class="icon-sm icon-spin" aria-hidden="true" />
            {{ saving ? t("settings.saving") : t("settings.save") }}
          </button>
        </div>
      </Transition>
    </template>
    <div v-if="loading && !settings" class="loading-state">
      <span class="loading-spinner" aria-hidden="true" />
      <p class="page-meta">{{ t("settings.loading") }}</p>
    </div>

    <p v-else-if="loadError && !settings" class="alert-error">{{ loadError }}</p>

    <template v-else-if="settings">
      <p v-if="saveError" class="alert-error settings-save-alert" role="alert">{{ saveError }}</p>

      <form id="settings-form" class="settings-form-shell" @submit.prevent="submit">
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
                :class="{
                  'settings-service-icon-ok': item.status === 'ok' || item.status === 'loading',
                  'settings-service-icon-down': item.status === 'down',
                  'settings-service-icon-idle': item.status === 'idle',
                }"
              >
                <component :is="item.icon" aria-hidden="true" />
              </span>
              <div class="settings-service-body">
                <div class="settings-service-top">
                  <span class="settings-service-name">{{ item.label }}</span>
                  <span
                    class="settings-service-badge"
                    :class="{
                      'settings-service-badge-ok': item.status === 'ok' || item.status === 'loading',
                      'settings-service-badge-down': item.status === 'down',
                      'settings-service-badge-idle': item.status === 'idle',
                    }"
                  >
                    {{ t(item.badgeKey) }}
                  </span>
                </div>
                <p
                  class="settings-service-desc"
                  :class="{ 'settings-service-desc-error': item.status === 'down' }"
                >
                  {{ item.desc }}
                </p>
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
                <input
                  v-model="provider"
                  class="sr-only"
                  type="radio"
                  name="ai-provider"
                  :value="option.value"
                  :disabled="saving"
                />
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
              <label class="settings-field-block" for="openai-base-url">
                <span class="settings-field-label">{{ t("settings.openaiBaseUrl") }}</span>
                <input
                  id="openai-base-url"
                  v-model="openaiBaseUrl"
                  type="url"
                  class="field field-input"
                  autocomplete="off"
                  :placeholder="t('settings.openaiBaseUrlPlaceholder')"
                />
                <span class="settings-field-hint">{{ t("settings.openaiBaseUrlHint") }}</span>
              </label>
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
                <input
                  id="openai-model"
                  v-model="openaiModel"
                  type="text"
                  class="field field-input"
                  autocomplete="off"
                  :placeholder="t('settings.openaiModelPlaceholder')"
                />
                <span class="settings-field-hint">{{ t("settings.openaiModelHint") }}</span>
              </label>
              <p v-if="openaiKeyTouched" class="settings-field-hint">{{ t("settings.testAiSaveFirst") }}</p>
              <button
                type="button"
                class="btn-ghost btn-sm settings-test-ai-btn"
                :disabled="!canTestOpenAi || testingAi || saving"
                @click="testOpenAiConnection"
              >
                {{ testingAi ? t("settings.testAiRunning") : t("settings.testAi") }}
              </button>
              <p v-if="testAiMessage" class="settings-test-ai-ok">{{ testAiMessage }}</p>
              </div>
            </Transition>
          </div>
        </div>
      </section>
      </LocaleSurface>
    </form>
    </template>
  </PageShell>
</template>
