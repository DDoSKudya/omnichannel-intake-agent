import { ref } from "vue";

import { formatApiError } from "@/api/client";
import { getSettings, patchSettings } from "@/api/settings";
import type { AiProvider, SettingsView } from "@/types/settings";

export function useSettings() {
  const settings = ref<SettingsView | null>(null);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function load() {
    loading.value = true;
    error.value = null;
    try {
      settings.value = await getSettings();
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      loading.value = false;
    }
  }

  async function save(patch: {
    provider?: AiProvider;
    fallback_to_rule_based?: boolean;
    openai_api_key?: string;
    openai_model?: string;
  }) {
    saving.value = true;
    error.value = null;
    try {
      settings.value = await patchSettings({
        ai:
          patch.provider !== undefined ||
          patch.fallback_to_rule_based !== undefined ||
          patch.openai_api_key !== undefined ||
          patch.openai_model !== undefined
            ? {
                provider: patch.provider,
                fallback_to_rule_based: patch.fallback_to_rule_based,
                openai_api_key: patch.openai_api_key,
                openai_model: patch.openai_model,
              }
            : undefined,
      });
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      saving.value = false;
    }
  }

  return {
    settings,
    loading,
    saving,
    error,
    load,
    save,
  };
}
