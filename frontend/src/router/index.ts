import { createRouter, createWebHistory } from "vue-router";

import AppLayout from "@/components/layout/AppLayout.vue";
import IntakeView from "@/views/IntakeView.vue";
import RequestDetailView from "@/views/RequestDetailView.vue";
import RequestsListView from "@/views/RequestsListView.vue";
import SettingsView from "@/views/SettingsView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      component: AppLayout,
      children: [
        { path: "", name: "requests", component: RequestsListView },
        { path: "intake", name: "intake", component: IntakeView },
        { path: "intake/text", redirect: { name: "intake", query: { mode: "text" } } },
        { path: "intake/voice", redirect: { name: "intake", query: { mode: "voice" } } },
        { path: "requests/:id", name: "request-detail", component: RequestDetailView },
        { path: "settings", name: "settings", component: SettingsView },
      ],
    },
  ],
});

export default router;
