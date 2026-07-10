import { describe, expect, it } from "vitest";

import { formatRequestSummary } from "./requestSummary";

function t(key: string, params?: Record<string, string | number>): string {
  if (key === "requestSummary.withContact" && params) {
    return `Issue: ${params.issue}; Contact: ${params.contact}`;
  }
  if (key === "requestSummary.withoutContact" && params) {
    return `Issue: ${params.issue}`;
  }
  return key;
}

describe("formatRequestSummary", () => {
  // P0: details override stored summary (valid non-empty str)
  it("prefers issue_description from details over stored summary", () => {
    const result = formatRequestSummary(
      "Customer reports legacy issue. Contact: old@test.com.",
      t,
      { issue_description: "Router offline", contact: "+38269123456" },
    );
    expect(result).toBe("Issue: Router offline; Contact: +38269123456");
  });

  // P0: Optional — empty issue in details falls back to parsing
  it("falls back to stored summary when details issue is blank", () => {
    const result = formatRequestSummary(
      "Customer reports billing error. Contact: pay@corp.com.",
      t,
      { issue_description: "   ", contact: "ignored" },
    );
    expect(result).toBe("Issue: billing error; Contact: pay@corp.com");
  });

  // P0: parsed English / Russian stored formats
  it.each([
    [
      "Customer reports slow internet. Contact: anna@example.com.",
      "Issue: slow internet; Contact: anna@example.com",
    ],
    ["Customer reports device failure.", "Issue: device failure"],
    [
      "Клиент сообщает: нет связи. Контакт: +38269123456.",
      "Issue: нет связи; Contact: +38269123456",
    ],
    ["Клиент сообщает: сломался роутер.", "Issue: сломался роутер"],
  ])("parses stored summary %s", (summary, expected) => {
    expect(formatRequestSummary(summary, t)).toBe(expected);
  });

  // P0: placeholder issues → unknownIssue
  it.each([
    ["Customer reports an issue. Contact: a@b.com.", "an issue"],
    ["Клиент сообщает: о проблеме. Контакт: a@b.com.", "о проблеме"],
  ])("maps placeholder in %s", (summary, placeholder) => {
    const result = formatRequestSummary(summary, t);
    expect(result).toContain("requestSummary.unknownIssue");
    expect(result).not.toContain(placeholder);
  });

  // P0: unparsable input — return as-is
  it("returns raw summary when format is not recognized", () => {
    expect(formatRequestSummary("Legacy free-text summary", t)).toBe(
      "Legacy free-text summary",
    );
  });
});
