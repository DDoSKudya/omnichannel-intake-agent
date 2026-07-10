import { ref } from "vue";

export type ToastVariant = "success" | "error";

export type ToastItem = {
  id: number;
  message: string;
  variant: ToastVariant;
};

const toasts = ref<ToastItem[]>([]);
let nextId = 1;

function dismiss(id: number) {
  toasts.value = toasts.value.filter((toast) => toast.id !== id);
}

function push(message: string, variant: ToastVariant = "success") {
  const id = nextId++;
  toasts.value.push({ id, message, variant });
  window.setTimeout(() => dismiss(id), 3200);
}

export function useToast() {
  return {
    toasts,
    success: (message: string) => push(message, "success"),
    error: (message: string) => push(message, "error"),
    dismiss,
  };
}
