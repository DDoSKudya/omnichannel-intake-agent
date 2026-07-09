<script setup lang="ts">
import { onMounted, ref } from "vue";

const apiStatus = ref<"loading" | "ok" | "error">("loading");

onMounted(async () => {
  try {
    const response = await fetch("/api/v1/health");
    apiStatus.value = response.ok ? "ok" : "error";
  } catch {
    apiStatus.value = "error";
  }
});
</script>

<template>
  <section class="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
    <h2 class="text-2xl font-semibold tracking-tight">Intake console</h2>
    <p class="mt-2 max-w-2xl text-slate-600">
      Core stack is running. Intake flows will be added in the next phases.
    </p>
    <dl class="mt-6 grid gap-4 sm:grid-cols-2">
      <div class="rounded-xl bg-slate-50 p-4">
        <dt class="text-sm text-slate-500">API health</dt>
        <dd class="mt-1 text-base font-medium">
          <span v-if="apiStatus === 'loading'">Checking…</span>
          <span v-else-if="apiStatus === 'ok'" class="text-emerald-700">ok</span>
          <span v-else class="text-red-700">unavailable</span>
        </dd>
      </div>
      <div class="rounded-xl bg-slate-50 p-4">
        <dt class="text-sm text-slate-500">Frontend</dt>
        <dd class="mt-1 text-base font-medium text-emerald-700">served via nginx</dd>
      </div>
    </dl>
  </section>
</template>
