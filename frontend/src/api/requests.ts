import { apiFetch } from "@/api/client";
import type {
  IntakePreview,
  IntakeRequestDetail,
  IntakeRequestListItem,
  TextIntakeCreate,
} from "@/types/intake";

export type ListRequestsParams = {
  channel?: "text" | "voice";
  needs_human?: boolean;
  limit?: number;
  offset?: number;
};

const OPTIONAL_TEXT_FIELDS = [
  "company_name",
  "city_or_region",
  "preferred_contact_method",
  "callback_time",
  "account_or_order_id",
  "product_or_service",
  "urgency",
  "issue_started_when",
  "notes",
] as const;

export function listRequests(params: ListRequestsParams = {}): Promise<IntakeRequestListItem[]> {
  const search = new URLSearchParams();
  if (params.channel) {
    search.set("channel", params.channel);
  }
  if (params.needs_human !== undefined) {
    search.set("needs_human", String(params.needs_human));
  }
  if (params.limit !== undefined) {
    search.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    search.set("offset", String(params.offset));
  }

  const query = search.toString();
  const path = query ? `/requests?${query}` : "/requests";
  return apiFetch<IntakeRequestListItem[]>(path);
}

export function getRequest(requestId: string): Promise<IntakeRequestDetail> {
  return apiFetch<IntakeRequestDetail>(`/requests/${requestId}`);
}

function appendTextIntakeFields(form: FormData, body: TextIntakeCreate): void {
  form.set("customer_name", body.customer_name);
  form.set("contact", body.contact);
  form.set("issue_description", body.issue_description);
  form.set("locale", body.locale ?? "en");

  for (const field of OPTIONAL_TEXT_FIELDS) {
    const value = body[field];
    if (value) {
      form.set(field, value);
    }
  }

  for (const file of body.files ?? []) {
    form.append("files", file);
  }
}

export function previewTextIntake(body: TextIntakeCreate): Promise<IntakePreview> {
  const form = new FormData();
  appendTextIntakeFields(form, body);
  return apiFetch<IntakePreview>("/intake/text/preview", {
    method: "POST",
    body: form,
  });
}

export function createTextIntake(body: TextIntakeCreate): Promise<IntakeRequestDetail> {
  const form = new FormData();
  appendTextIntakeFields(form, body);
  return apiFetch<IntakeRequestDetail>("/intake/text", {
    method: "POST",
    body: form,
  });
}

export function attachmentUrl(downloadPath: string): string {
  return downloadPath.startsWith("/api/") ? downloadPath : `/api/v1${downloadPath.replace(/^\/api\/v1/, "")}`;
}

export function updateRequestStatus(
  requestId: string,
  status: "open" | "completed",
): Promise<IntakeRequestDetail> {
  return apiFetch<IntakeRequestDetail>(`/requests/${requestId}`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}

export function deleteRequest(requestId: string): Promise<void> {
  return apiFetch<void>(`/requests/${requestId}`, {
    method: "DELETE",
  });
}
