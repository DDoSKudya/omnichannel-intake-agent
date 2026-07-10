import { onMounted, onUnmounted, ref } from "vue";

import { formatApiError } from "@/api/client";
import { listRequests } from "@/api/requests";
import type { IntakeRequestListItem } from "@/types/intake";

const POLL_MS = 3_000;
const REFRESH_SPIN_MS = 800;

export function useRequests() {
  const items = ref<IntakeRequestListItem[]>([]);
  const loading = ref(false);
  const refreshing = ref(false);
  const refreshSpinKey = ref(0);
  const hasLoaded = ref(false);
  const error = ref<string | null>(null);

  let pollTimer: ReturnType<typeof setInterval> | null = null;

  async function load(options: { manual?: boolean } = {}) {
    const manual = options.manual ?? false;
    if (manual && refreshing.value) {
      return;
    }

    const isFirstLoad = !hasLoaded.value;
    if (isFirstLoad) {
      loading.value = true;
    }
    if (manual) {
      refreshSpinKey.value += 1;
      refreshing.value = true;
    }
    error.value = null;

    const refreshStartedAt = manual ? Date.now() : 0;

    try {
      items.value = await listRequests();
    } catch (err) {
      error.value = formatApiError(err);
    } finally {
      if (manual) {
        const elapsed = Date.now() - refreshStartedAt;
        const remaining = REFRESH_SPIN_MS - elapsed;
        if (remaining > 0) {
          await new Promise((resolve) => {
            setTimeout(resolve, remaining);
          });
        }
        refreshing.value = false;
      }
      if (isFirstLoad) {
        loading.value = false;
        hasLoaded.value = true;
      }
    }
  }

  function startPolling() {
    stopPolling();
    pollTimer = setInterval(() => {
      void load();
    }, POLL_MS);
  }

  function stopPolling() {
    if (pollTimer !== null) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  onMounted(() => {
    startPolling();
  });

  onUnmounted(() => {
    stopPolling();
  });

  return {
    items,
    loading,
    refreshing,
    refreshSpinKey,
    error,
    hasLoaded,
    load,
    startPolling,
    stopPolling,
  };
}
