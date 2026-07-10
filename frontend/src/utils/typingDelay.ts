/** Minimum time the agent "typing" indicator stays visible in local (rule-based) chat. */
export const LOCAL_AGENT_TYPING_MIN_MS = 900;

export function isLocalDialogueStep(step: string | null): boolean {
  return step !== null && step !== "llm" && step !== "done";
}

export async function waitMinDelay(startedAt: number, minMs: number): Promise<void> {
  const remaining = minMs - (Date.now() - startedAt);
  if (remaining > 0) {
    await new Promise((resolve) => setTimeout(resolve, remaining));
  }
}

export async function waitForLocalAgentTyping(
  step: string | null,
  startedAt: number,
): Promise<void> {
  if (!isLocalDialogueStep(step)) {
    return;
  }
  await waitMinDelay(startedAt, LOCAL_AGENT_TYPING_MIN_MS);
}
