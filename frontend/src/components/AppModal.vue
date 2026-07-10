<script setup lang="ts">
import { XMarkIcon } from "@heroicons/vue/24/outline";
import { onMounted, onUnmounted, watch } from "vue";

import { useI18n } from "@/composables/useI18n";

const props = defineProps<{
  open: boolean;
  title?: string;
  size?: "default" | "large";
  bodyFit?: boolean;
}>();

const emit = defineEmits<{
  close: [];
}>();

const { t, currentLocale } = useI18n();

function onKeydown(event: KeyboardEvent) {
  if (event.key === "Escape" && props.open) {
    emit("close");
  }
}

watch(
  () => props.open,
  (isOpen) => {
    document.body.style.overflow = isOpen ? "hidden" : "";
  },
);

onMounted(() => {
  window.addEventListener("keydown", onKeydown);
});

onUnmounted(() => {
  window.removeEventListener("keydown", onKeydown);
  document.body.style.overflow = "";
});
</script>

<template>
  <Teleport to="body">
    <Transition name="modal-fade">
      <div v-if="open" class="app-modal-overlay" @click.self="emit('close')">
        <div
          class="app-modal-panel"
          :class="{
            'app-modal-panel-large': size === 'large',
            'app-modal-panel-fit': bodyFit,
          }"
          role="dialog"
          aria-modal="true"
          :aria-label="title"
        >
          <header v-if="title" class="app-modal-header">
            <h2 class="app-modal-title locale-text-host">
              <Transition name="locale-text" mode="out-in">
                <span :key="`${currentLocale}:${title}`" class="locale-text">{{ title }}</span>
              </Transition>
            </h2>
            <button type="button" class="app-modal-close" :aria-label="t('common.close')" @click="emit('close')">
              <XMarkIcon class="icon-sm" aria-hidden="true" />
            </button>
          </header>
          <div class="app-modal-body" :class="{ 'app-modal-body-fit': bodyFit }">
            <slot />
          </div>
          <footer v-if="$slots.footer" class="app-modal-footer">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
