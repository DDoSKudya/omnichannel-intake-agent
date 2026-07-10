<script setup lang="ts">
import { computed } from "vue";

import { useI18n } from "@/composables/useI18n";
import type { AppLocale } from "@/i18n";

const { t, currentLocale, setLocale } = useI18n();

const options: { value: AppLocale; flag: string; labelKey: "common.languageEn" | "common.languageRu" }[] = [
  { value: "en", flag: "🇬🇧", labelKey: "common.languageEn" },
  { value: "ru", flag: "🇷🇺", labelKey: "common.languageRu" },
];

const currentOption = computed(
  () => options.find((option) => option.value === currentLocale.value) ?? options[0],
);

const otherLocale = computed(() => (currentLocale.value === "en" ? "ru" : "en"));

function toggleLocale() {
  setLocale(otherLocale.value);
}
</script>

<template>
  <div class="language-switcher">
    <button
      type="button"
      class="language-switcher-compact-btn"
      :aria-label="t('settings.language')"
      :title="t(currentOption.labelKey)"
      @click="toggleLocale"
    >
      <Transition name="locale-flag" mode="out-in">
        <span :key="currentLocale" class="language-flag" aria-hidden="true">{{ currentOption.flag }}</span>
      </Transition>
    </button>

    <div class="language-switcher-expanded">
      <p class="language-switcher-label locale-text-host">
        <Transition name="locale-text" mode="out-in">
          <span :key="`${currentLocale}-language-label`" class="locale-text">{{ t("settings.language") }}</span>
        </Transition>
      </p>
      <div class="language-switcher-options" role="group" :aria-label="t('settings.language')">
        <button
          v-for="option in options"
          :key="option.value"
          type="button"
          class="language-switcher-btn"
          :class="{ 'language-switcher-btn-active': currentLocale === option.value }"
          @click="setLocale(option.value)"
        >
          <span class="language-flag" aria-hidden="true">{{ option.flag }}</span>
          <span class="language-switcher-btn-label locale-text-host">
            <Transition name="locale-text" mode="out-in">
              <span :key="`${currentLocale}-${option.labelKey}`" class="locale-text">
                {{ t(option.labelKey) }}
              </span>
            </Transition>
          </span>
        </button>
      </div>
    </div>
  </div>
</template>
