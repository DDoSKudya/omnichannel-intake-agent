export type AiProvider = "rule_based" | "ollama" | "openai";

export type AiSettingsView = {
  provider: AiProvider;
  fallback_to_rule_based: boolean;
  ollama_available: boolean;
  ollama_model_loaded: boolean;
  ollama_error: string | null;
  openai_configured: boolean;
  openai_available: boolean;
  openai_error: string | null;
  openai_base_url: string;
  openai_model: string;
};

export type SettingsView = {
  ai: AiSettingsView;
};

export type TestAiResponse = {
  provider: AiProvider;
  request_type: string;
  summary: string;
  needs_human: boolean;
};

export type SettingsPatch = {
  ai?: {
    provider?: AiProvider;
    fallback_to_rule_based?: boolean;
    openai_api_key?: string;
    openai_base_url?: string;
    openai_model?: string;
  };
};
