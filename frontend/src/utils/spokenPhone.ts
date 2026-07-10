const SPOKEN_PHONE_RE = /\+?\d[\d\s\-().]{4,}\d/g;

export function compactSpokenPhoneDigits(text: string): string {
  return text.replace(SPOKEN_PHONE_RE, (match) => match.replace(/\D/g, ""));
}
