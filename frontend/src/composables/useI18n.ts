import { computed, ref } from "vue";

import {
  type AppLocale,
  getStoredLocale,
  persistLocale,
  resolveMessage,
} from "@/i18n";

const locale = ref<AppLocale>(getStoredLocale());

function interpolate(text: string, params?: Record<string, string | number>): string {
  if (!params) {
    return text;
  }
  return Object.entries(params).reduce(
    (result, [key, value]) => result.replace(`{${key}}`, String(value)),
    text,
  );
}

export function useI18n() {
  const t = (key: string, params?: Record<string, string | number>): string => {
    const value = resolveMessage(locale.value, key);
    if (typeof value !== "string") {
      return key;
    }
    return interpolate(value, params);
  };

  const tm = (key: string): string[] => {
    const value = resolveMessage(locale.value, key);
    return Array.isArray(value) ? value.map(String) : [];
  };

  const setLocale = (next: AppLocale) => {
    locale.value = next;
    persistLocale(next);
  };

  const currentLocale = computed(() => locale.value);

  const formatDate = (value: string): string => {
    return new Intl.DateTimeFormat(locale.value, {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(value));
  };

  return {
    t,
    tm,
    setLocale,
    currentLocale,
    formatDate,
  };
}
