import en from "@/i18n/locales/en";
import ru from "@/i18n/locales/ru";

export type AppLocale = "en" | "ru";

const LOCALE_STORAGE_KEY = "intake-locale";

export const messages = { en, ru } as const;

export function getStoredLocale(): AppLocale {
  const stored = localStorage.getItem(LOCALE_STORAGE_KEY);
  if (stored === "en" || stored === "ru") {
    return stored;
  }
  return navigator.language.toLowerCase().startsWith("ru") ? "ru" : "en";
}

export function persistLocale(locale: AppLocale): void {
  localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  document.documentElement.lang = locale;
}

export function resolveMessage(locale: AppLocale, path: string): unknown {
  return path.split(".").reduce<unknown>((acc, part) => {
    if (acc && typeof acc === "object" && part in acc) {
      return (acc as Record<string, unknown>)[part];
    }
    return undefined;
  }, messages[locale]);
}

persistLocale(getStoredLocale());
