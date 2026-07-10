import "@fontsource-variable/inter";

import { createApp } from "vue";

import App from "./App.vue";
import { vWheelScroll } from "./directives/wheelScroll";
import router from "./router";
import "./styles/index.css";

createApp(App).use(router).directive("wheel-scroll", vWheelScroll).mount("#app");
