export type AiProvider = "rule_based" | "ollama" | "openai";

export const OPENAI_MODELS = [
  "gpt-4o-mini",
  "gpt-4o",
  "gpt-4.1-mini",
  "gpt-4.1",
] as const;

export type AiSettingsView = {
  provider: AiProvider;
  fallback_to_rule_based: boolean;
  ollama_available: boolean;
  openai_configured: boolean;
  openai_model: string;
};

export type SettingsView = {
  ai: AiSettingsView;
};

export type SettingsPatch = {
  ai?: {
    provider?: AiProvider;
    fallback_to_rule_based?: boolean;
    openai_api_key?: string;
    openai_model?: string;
  };
};
