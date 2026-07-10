import { apiFetch } from "@/api/client";
import type { SettingsPatch, SettingsView, TestAiResponse } from "@/types/settings";

export function getSettings(): Promise<SettingsView> {
  return apiFetch<SettingsView>("/settings");
}

export function patchSettings(body: SettingsPatch): Promise<SettingsView> {
  return apiFetch<SettingsView>("/settings", {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function testAiAnalysis(text?: string): Promise<TestAiResponse> {
  return apiFetch<TestAiResponse>("/settings/test-ai", {
    method: "POST",
    body: JSON.stringify({
      text: text ?? "I was charged twice for my subscription.",
    }),
  });
}
