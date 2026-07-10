import { describe, expect, it } from "vitest";

import { fileExtension } from "./fileExtension";

describe("fileExtension", () => {
  // P0: valid extension class
  it.each([
    ["report.pdf", "PDF"],
    ["archive.tar.gz", "GZ"],
    ["photo.JPEG", "JPEG"],
  ])("extracts extension from %s", (filename, expected) => {
    expect(fileExtension(filename)).toBe(expected);
  });

  // P0: invalid / boundary — no usable extension
  it.each([
    ["readme", "FILE"],
    [".hidden", "FILE"],
    ["file.", "FILE"],
    ["", "FILE"],
  ])("returns FILE for %j", (filename, expected) => {
    expect(fileExtension(filename)).toBe(expected);
  });

  // P0: boundary — extension length capped at 5
  it("truncates long extensions to five characters", () => {
    expect(fileExtension("data.abcdefgh")).toBe("ABCDE");
  });
});
