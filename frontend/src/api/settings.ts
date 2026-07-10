import { apiFetch } from "@/api/client";
import type { SettingsPatch, SettingsView } from "@/types/settings";

export function getSettings(): Promise<SettingsView> {
  return apiFetch<SettingsView>("/settings");
}

export function patchSettings(body: SettingsPatch): Promise<SettingsView> {
  return apiFetch<SettingsView>("/settings", {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}
