import { describe, expect, it } from "vitest";

import {
  formatIntakeDetailValue,
  listRequestDataSections,
} from "./intakeFields";

const t = (path: string) => path;

const tWithTranslations = (path: string): string => {
  const known: Record<string, string> = {
    "textIntake.urgencyOptions.urgent": "Urgent",
    "textIntake.contactMethodOptions.email": "Email",
  };
  return known[path] ?? path;
};

describe("listRequestDataSections", () => {
  // P0: empty dict — no sections
  it("returns no sections when all fields are empty", () => {
    expect(listRequestDataSections({}, t)).toEqual([]);
  });

  // P0: single populated field
  it("includes only sections with non-empty values", () => {
    const sections = listRequestDataSections(
      { customer_name: "Anna", contact: "  " },
      t,
    );
    expect(sections).toHaveLength(1);
    expect(sections[0]?.sectionKey).toBe("client");
    expect(sections[0]?.fields[0]?.key).toBe("customer_name");
    expect(sections[0]?.fields[0]?.required).toBe(true);
  });
});

describe("formatIntakeDetailValue", () => {
  // P1: enum-like field — translated vs fallback to raw value
  it.each([
    ["urgent", "Urgent"],
    ["custom-value", "custom-value"],
  ])("urgency %s → %s", (value, expected) => {
    expect(formatIntakeDetailValue("urgency", value, tWithTranslations)).toBe(expected);
  });

  it.each([
    ["email", "Email"],
    ["telegram", "telegram"],
  ])("contact method %s → %s", (value, expected) => {
    expect(formatIntakeDetailValue("preferred_contact_method", value, tWithTranslations)).toBe(
      expected,
    );
  });

  // P0: plain string fields pass through
  it("returns raw value for non-option fields", () => {
    expect(formatIntakeDetailValue("customer_name", "Anna", t)).toBe("Anna");
  });
});
