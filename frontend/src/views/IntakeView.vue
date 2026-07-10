<script setup lang="ts">
import { computed, watch } from "vue";
import {
  ChatBubbleLeftRightIcon,
  DocumentTextIcon,
} from "@heroicons/vue/24/outline";
import { useRoute, useRouter } from "vue-router";

import PageNavCard from "@/components/layout/PageNavCard.vue";
import TextIntakePanel from "@/components/intake/TextIntakePanel.vue";
import AiChatIntakePanel from "@/components/intake/AiChatIntakePanel.vue";
import PageShell from "@/components/layout/PageShell.vue";
import { useI18n } from "@/composables/useI18n";

type IntakeMode = "text" | "voice";

const route = useRoute();
const router = useRouter();
const { t, currentLocale } = useI18n();

const mode = computed<IntakeMode>(() => (route.query.mode === "voice" ? "voice" : "text"));

const activeMeta = computed(() =>
  mode.value === "voice" ? t("voice.subtitle") : t("textIntake.subtitle"),
);

const splitClass = computed(() =>
  mode.value === "text" ? "intake-split-text-active" : "intake-split-voice-active",
);

function setMode(next: IntakeMode) {
  if (next === mode.value) {
    return;
  }
  void router.replace({ name: "intake", query: { mode: next } });
}

watch(
  () => route.query.mode,
  (value) => {
    if (value !== "text" && value !== "voice" && value !== undefined) {
      void router.replace({ name: "intake", query: { mode: "text" } });
    }
  },
  { immediate: true },
);
</script>

<template>
  <PageShell :title="t('intake.title')" :meta="activeMeta" fill>
    <template #actions>
      <PageNavCard to="/" :title="t('common.backToList')" :meta="t('common.backToListMeta')" />
    </template>

    <p class="intake-switch-hint locale-text-host">
      <Transition name="locale-text" mode="out-in">
        <span :key="`${currentLocale}-${mode}`" class="locale-text">{{ t("intake.switchHint") }}</span>
      </Transition>
    </p>

    <div class="intake-split" :class="splitClass">
      <section
        class="intake-pane intake-pane-text"
        :class="mode === 'text' ? 'intake-pane-expanded' : 'intake-pane-collapsed'"
      >
        <button
          v-if="mode !== 'text'"
          type="button"
          class="intake-pane-rail"
          :aria-label="t('intake.openText')"
          @click="setMode('text')"
        >
          <DocumentTextIcon class="intake-pane-rail-icon" aria-hidden="true" />
          <span class="intake-pane-rail-label">{{ t("intake.textTab") }}</span>
        </button>

        <Transition name="intake-pane-fade" mode="out-in">
          <div
            v-if="mode === 'text'"
            key="text"
            class="intake-pane-content"
            aria-hidden="false"
          >
            <KeepAlive>
              <TextIntakePanel :active="mode === 'text'" :show-header-icon="false" />
            </KeepAlive>
          </div>
        </Transition>
      </section>

      <section
        class="intake-pane intake-pane-voice"
        :class="mode === 'voice' ? 'intake-pane-expanded' : 'intake-pane-collapsed'"
      >
        <button
          v-if="mode !== 'voice'"
          type="button"
          class="intake-pane-rail"
          :aria-label="t('intake.openVoice')"
          @click="setMode('voice')"
        >
          <ChatBubbleLeftRightIcon class="intake-pane-rail-icon" aria-hidden="true" />
          <span class="intake-pane-rail-label">{{ t("intake.voiceTab") }}</span>
        </button>

        <Transition name="intake-pane-fade" mode="out-in">
          <div
            v-if="mode === 'voice'"
            key="voice"
            class="intake-pane-content"
            aria-hidden="false"
          >
            <KeepAlive>
              <AiChatIntakePanel :active="mode === 'voice'" />
            </KeepAlive>
          </div>
        </Transition>
      </section>
    </div>
  </PageShell>
</template>
