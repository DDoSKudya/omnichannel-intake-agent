import { onBeforeUnmount, ref } from "vue";

export type SpeechLocale = "ru-RU" | "en-US";
export type SpeechLocaleMode = "auto" | SpeechLocale;

function getSpeechRecognitionCtor(): (new () => SpeechRecognition) | undefined {
  if (typeof window === "undefined") {
    return undefined;
  }
  return window.SpeechRecognition ?? window.webkitSpeechRecognition;
}

export function detectSpokenLanguage(text: string): "ru" | "en" {
  const cyrillic = (text.match(/[а-яё]/gi) ?? []).length;
  const latin = (text.match(/[a-z]/gi) ?? []).length;
  if (cyrillic === 0 && latin === 0) {
    return "en";
  }
  return cyrillic >= latin ? "ru" : "en";
}

function guessLocaleFromNavigator(): SpeechLocale {
  const lang = navigator.language.toLowerCase();
  return lang.startsWith("ru") ? "ru-RU" : "en-US";
}

function resolveRecognitionLang(mode: SpeechLocaleMode): SpeechLocale {
  if (mode === "auto") {
    return guessLocaleFromNavigator();
  }
  return mode;
}

function alternateLocale(locale: SpeechLocale): SpeechLocale {
  return locale === "ru-RU" ? "en-US" : "ru-RU";
}

export function useSpeechToText(defaultMode: SpeechLocaleMode = "auto") {
  const supported = ref(Boolean(getSpeechRecognitionCtor()));
  const listening = ref(false);
  const speechMode = ref<SpeechLocaleMode>(defaultMode);
  const detectedLanguage = ref<"ru" | "en" | null>(null);

  let recognition: SpeechRecognition | null = null;
  let sessionCallback: ((text: string, isFinal: boolean) => void) | null = null;
  let sessionFinals: string[] = [];
  let sessionLang: SpeechLocale = "en-US";
  let autoRetried = false;

  const Ctor = getSpeechRecognitionCtor();
  if (Ctor) {
    recognition = new Ctor();
    recognition.interimResults = true;

    recognition.onend = () => {
      if (!listening.value) {
        return;
      }
      if (recognition?.continuous) {
        recognition.start();
        return;
      }
      listening.value = false;
    };

    recognition.onerror = (event: Event) => {
      const errorEvent = event as SpeechRecognitionErrorEvent;
      if (
        speechMode.value === "auto" &&
        !autoRetried &&
        errorEvent.error === "no-speech" &&
        sessionCallback
      ) {
        autoRetried = true;
        sessionLang = alternateLocale(sessionLang);
        startRecognition(sessionCallback, true);
        return;
      }
      listening.value = false;
    };
  }

  onBeforeUnmount(() => {
    recognition?.stop();
  });

  function setSpeechMode(mode: SpeechLocaleMode) {
    speechMode.value = mode;
  }

  function stop() {
    recognition?.stop();
    listening.value = false;
    sessionCallback = null;
    sessionFinals = [];
    autoRetried = false;
  }

  function startRecognition(
    onTranscript: (text: string, isFinal: boolean) => void,
    continuous: boolean,
  ): boolean {
    if (!recognition || listening.value) {
      return false;
    }

    sessionCallback = onTranscript;
    sessionFinals = [];
    sessionLang = resolveRecognitionLang(speechMode.value);
    recognition.continuous = continuous;
    recognition.lang = sessionLang;

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index];
        const transcript = result[0]?.transcript?.trim();
        if (!transcript) {
          continue;
        }
        if (result.isFinal) {
          sessionFinals.push(transcript);
        }
        const combined = sessionFinals.join(" ");
        const preview = combined
          ? result.isFinal
            ? combined
            : `${combined} ${transcript}`.trim()
          : transcript;
        if (preview) {
          detectedLanguage.value = detectSpokenLanguage(preview);
          onTranscript(preview, result.isFinal);
        }
      }
    };

    listening.value = true;
    recognition.start();
    return true;
  }

  function listen(onTranscript: (text: string, isFinal: boolean) => void): boolean {
    autoRetried = false;
    return startRecognition(onTranscript, false);
  }

  function listenContinuous(onTranscript: (text: string, isFinal: boolean) => void): boolean {
    autoRetried = false;
    return startRecognition(onTranscript, true);
  }

  function toggle(onTranscript: (text: string, isFinal: boolean) => void): void {
    if (listening.value) {
      stop();
      return;
    }
    listen(onTranscript);
  }

  return {
    supported,
    listening,
    speechMode,
    detectedLanguage,
    setSpeechMode,
    stop,
    listen,
    listenContinuous,
    toggle,
  };
}
