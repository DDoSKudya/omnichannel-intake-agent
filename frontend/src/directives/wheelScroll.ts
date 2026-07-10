import type { Directive } from "vue";

function onWheel(event: WheelEvent) {
  const element = event.currentTarget as HTMLElement;
  if (element.scrollWidth <= element.clientWidth) {
    return;
  }

  const delta =
    Math.abs(event.deltaX) > Math.abs(event.deltaY) ? event.deltaX : event.deltaY;
  if (delta === 0) {
    return;
  }

  event.preventDefault();
  element.scrollLeft += delta;
}

export const vWheelScroll: Directive = {
  mounted(element) {
    element.addEventListener("wheel", onWheel, { passive: false });
  },
  unmounted(element) {
    element.removeEventListener("wheel", onWheel);
  },
};
