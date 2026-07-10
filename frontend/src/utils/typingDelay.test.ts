import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  LOCAL_AGENT_TYPING_MIN_MS,
  isLocalDialogueStep,
  waitForLocalAgentTyping,
  waitMinDelay,
} from "./typingDelay";

describe("isLocalDialogueStep", () => {
  // P0: enum-like step classes
  it.each([
    [null, false],
    ["llm", false],
    ["done", false],
    ["ask_name", true],
    ["ask_contact", true],
  ])("step %s → %s", (step, expected) => {
    expect(isLocalDialogueStep(step)).toBe(expected);
  });
});

describe("waitMinDelay", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  // P0: boundary at min duration
  it("waits when elapsed time is below minimum", async () => {
    const startedAt = Date.now();
    const promise = waitMinDelay(startedAt, 100);
    await vi.advanceTimersByTimeAsync(100);
    await promise;
    expect(vi.getTimerCount()).toBe(0);
  });

  it("does not wait when minimum already elapsed", async () => {
    const startedAt = Date.now() - LOCAL_AGENT_TYPING_MIN_MS;
    await waitMinDelay(startedAt, LOCAL_AGENT_TYPING_MIN_MS);
    expect(vi.getTimerCount()).toBe(0);
  });
});

describe("waitForLocalAgentTyping", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("skips delay for LLM step", async () => {
    await waitForLocalAgentTyping("llm", Date.now());
    expect(vi.getTimerCount()).toBe(0);
  });

  it("applies delay for rule-based step", async () => {
    const promise = waitForLocalAgentTyping("ask_name", Date.now());
    await vi.advanceTimersByTimeAsync(LOCAL_AGENT_TYPING_MIN_MS);
    await promise;
    expect(vi.getTimerCount()).toBe(0);
  });
});
