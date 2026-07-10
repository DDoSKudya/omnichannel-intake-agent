import type { IntakeDetails } from "@/types/intake";

type ParsedSummary = {
  issue: string;
  contact?: string;
};

const EN_WITH_CONTACT = /^Customer reports (.+)\. Contact: (.+)\.$/;
const EN_NO_CONTACT = /^Customer reports (.+)\.$/;
const RU_WITH_CONTACT = /^Клиент сообщает: (.+)\. Контакт: (.+)\.$/;
const RU_NO_CONTACT = /^Клиент сообщает: (.+)\.$/;

const PLACEHOLDER_ISSUES = new Set(["an issue", "о проблеме"]);

function parseStoredSummary(summary: string): ParsedSummary | null {
  const trimmed = summary.trim();
  let match = trimmed.match(EN_WITH_CONTACT);
  if (match) {
    return { issue: match[1], contact: match[2] };
  }
  match = trimmed.match(EN_NO_CONTACT);
  if (match) {
    return { issue: match[1] };
  }
  match = trimmed.match(RU_WITH_CONTACT);
  if (match) {
    return { issue: match[1], contact: match[2] };
  }
  match = trimmed.match(RU_NO_CONTACT);
  if (match) {
    return { issue: match[1] };
  }
  return null;
}

function normalizeIssue(
  issue: string,
  t: (key: string, params?: Record<string, string | number>) => string,
): string {
  const trimmed = issue.trim();
  if (!trimmed || PLACEHOLDER_ISSUES.has(trimmed.toLowerCase())) {
    return t("requestSummary.unknownIssue");
  }
  return trimmed;
}

export function formatRequestSummary(
  summary: string,
  t: (key: string, params?: Record<string, string | number>) => string,
  details?: IntakeDetails,
): string {
  const issueFromDetails = details?.issue_description?.trim();
  const contactFromDetails = details?.contact?.trim();

  if (issueFromDetails) {
    const issue = normalizeIssue(issueFromDetails, t);
    const contact = contactFromDetails;
    if (contact) {
      return t("requestSummary.withContact", { issue, contact });
    }
    return t("requestSummary.withoutContact", { issue });
  }

  const parsed = parseStoredSummary(summary);
  if (parsed) {
    const issue = normalizeIssue(parsed.issue, t);
    const contact = parsed.contact?.trim() || contactFromDetails;
    if (contact) {
      return t("requestSummary.withContact", { issue, contact });
    }
    return t("requestSummary.withoutContact", { issue });
  }

  return summary;
}
