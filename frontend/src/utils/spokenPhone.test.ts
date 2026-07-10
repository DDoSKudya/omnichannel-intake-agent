import { describe, expect, it } from "vitest";

import { compactSpokenPhoneDigits } from "./spokenPhone";

describe("compactSpokenPhoneDigits", () => {
  // P0: valid phone-like substring
  it.each([
    ["call me at +382 69 123 456 please", "call me at 38269123456 please"],
  ])("compacts phone in %j", (input, expected) => {
    expect(compactSpokenPhoneDigits(input)).toBe(expected);
  });

  // P0: no phone — unchanged
  it.each([
    ["anna@example.com"],
    ["no digits long enough here"],
    [""],
  ])("leaves text without phone unchanged: %j", (input) => {
    expect(compactSpokenPhoneDigits(input)).toBe(input);
  });
});
