import { ref } from "vue";

import { formatApiError } from "@/api/client";
import { getSettings, patchSettings } from "@/api/settings";
import type { AiProvider, SettingsView } from "@/types/settings";

export function useSettings() {
  const settings = ref<SettingsView | null>(null);
  const loading = ref(false);
  const saving = ref(false);
  const loadError = ref<string | null>(null);
  const saveError = ref<string | null>(null);

  async function load() {
    loading.value = true;
    loadError.value = null;
    try {
      settings.value = await getSettings();
    } catch (err) {
      loadError.value = formatApiError(err);
    } finally {
      loading.value = false;
    }
  }

  async function save(patch: {
    provider?: AiProvider;
    fallback_to_rule_based?: boolean;
    openai_api_key?: string;
    openai_base_url?: string;
    openai_model?: string;
  }): Promise<boolean> {
    saving.value = true;
    saveError.value = null;
    try {
      settings.value = await patchSettings({
        ai:
          patch.provider !== undefined ||
          patch.fallback_to_rule_based !== undefined ||
          patch.openai_api_key !== undefined ||
          patch.openai_base_url !== undefined ||
          patch.openai_model !== undefined
            ? {
                provider: patch.provider,
                fallback_to_rule_based: patch.fallback_to_rule_based,
                openai_api_key: patch.openai_api_key,
                openai_base_url: patch.openai_base_url,
                openai_model: patch.openai_model,
              }
            : undefined,
      });
      return true;
    } catch (err) {
      saveError.value = formatApiError(err);
      return false;
    } finally {
      saving.value = false;
    }
  }

  function clearSaveError() {
    saveError.value = null;
  }

  return {
    settings,
    loading,
    saving,
    loadError,
    saveError,
    clearSaveError,
    load,
    save,
  };
}
