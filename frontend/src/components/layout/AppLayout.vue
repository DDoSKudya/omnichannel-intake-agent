<script setup lang="ts">
import { ref } from "vue";
import {
  Cog6ToothIcon,
  InboxStackIcon,
  PlusCircleIcon,
} from "@heroicons/vue/24/outline";
import { RouterLink, RouterView, useRoute } from "vue-router";

import AppIcon from "@/components/AppIcon.vue";
import LanguageSwitcher from "@/components/LanguageSwitcher.vue";
import { useI18n } from "@/composables/useI18n";

const route = useRoute();
const { t, currentLocale } = useI18n();
const sidebarExpanded = ref(false);

const navItems = [
  { to: "/", labelKey: "nav.requests", icon: InboxStackIcon, exact: true },
  { to: "/intake", labelKey: "nav.intake", icon: PlusCircleIcon, exact: false },
  { to: "/settings", labelKey: "nav.settings", icon: Cog6ToothIcon, exact: false },
] as const;

function isActive(item: (typeof navItems)[number]): boolean {
  if (item.to === "/") {
    return route.path === "/" || route.path.startsWith("/requests/");
  }
  if (item.to === "/intake") {
    return route.path.startsWith("/intake");
  }
  return route.path === item.to || route.path.startsWith(`${item.to}/`);
}

function expandSidebar() {
  sidebarExpanded.value = true;
}

function collapseSidebar() {
  sidebarExpanded.value = false;
}

function onSidebarFocusIn() {
  sidebarExpanded.value = true;
}

function onSidebarFocusOut(event: FocusEvent) {
  const sidebar = event.currentTarget as HTMLElement | null;
  const next = event.relatedTarget;
  if (sidebar && next instanceof Node && sidebar.contains(next)) {
    return;
  }
  sidebarExpanded.value = false;
}
</script>

<template>
  <div class="app-shell">
    <aside
      class="sidebar"
      :class="{ 'sidebar-expanded': sidebarExpanded }"
      @mouseleave="collapseSidebar"
      @focusin="onSidebarFocusIn"
      @focusout="onSidebarFocusOut"
    >
      <div class="sidebar-brand">
        <span
          class="sidebar-mark"
          aria-hidden="true"
          @mouseenter="expandSidebar"
        >
          <AppIcon icon-class="sidebar-mark-icon" />
        </span>
        <div class="sidebar-brand-copy">
          <div class="sidebar-title">{{ t("app.title") }}</div>
        </div>
      </div>

      <nav class="sidebar-nav" aria-label="Main">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :class="{ 'nav-link-active': isActive(item) }"
          :title="t(item.labelKey)"
          @mouseenter="expandSidebar"
        >
          <component :is="item.icon" class="nav-link-icon" />
          <Transition name="locale-text" mode="out-in">
            <span :key="`${currentLocale}-${item.labelKey}`" class="nav-link-label">
              {{ t(item.labelKey) }}
            </span>
          </Transition>
        </RouterLink>
      </nav>

      <div class="sidebar-footer" @mouseenter="expandSidebar">
        <div class="sidebar-card">
          <LanguageSwitcher />
        </div>
      </div>
    </aside>

    <div class="main-area">
      <main class="page">
        <RouterView v-slot="{ Component, route }">
          <Transition mode="out-in" name="page-fade">
            <component :is="Component" :key="route.path" />
          </Transition>
        </RouterView>
      </main>
    </div>
  </div>
</template>
