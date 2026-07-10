import type { IntakeDetails } from "@/types/intake";

export const INTAKE_REQUIRED_FIELDS = new Set<keyof IntakeDetails>([
  "customer_name",
  "contact",
  "issue_description",
]);

export const INTAKE_DETAIL_SECTIONS: Array<{
  sectionKey: "client" | "contact" | "issue" | "context";
  fields: Array<keyof IntakeDetails>;
}> = [
  {
    sectionKey: "client",
    fields: ["customer_name", "company_name", "city_or_region"],
  },
  {
    sectionKey: "contact",
    fields: ["contact", "preferred_contact_method", "callback_time"],
  },
  {
    sectionKey: "issue",
    fields: ["product_or_service", "urgency", "issue_started_when", "issue_description"],
  },
  {
    sectionKey: "context",
    fields: ["account_or_order_id"],
  },
];

export const INTAKE_DETAIL_FIELDS: Array<keyof IntakeDetails> = [
  "customer_name",
  "company_name",
  "city_or_region",
  "contact",
  "preferred_contact_method",
  "callback_time",
  "account_or_order_id",
  "product_or_service",
  "urgency",
  "issue_started_when",
  "issue_description",
];

export type RequestDataField = {
  key: keyof IntakeDetails;
  label: string;
  value: string;
  required: boolean;
  empty: boolean;
};

export type RequestDataSection = {
  sectionKey: string;
  title: string;
  fields: RequestDataField[];
};

const DETAIL_FIELD_LABEL_KEYS: Record<keyof IntakeDetails, string> = {
  customer_name: "detail.fields.customerName",
  company_name: "detail.fields.companyName",
  city_or_region: "detail.fields.cityOrRegion",
  contact: "detail.fields.contact",
  preferred_contact_method: "detail.fields.preferredContactMethod",
  callback_time: "detail.fields.callback",
  account_or_order_id: "detail.fields.accountOrOrderId",
  product_or_service: "detail.fields.productOrService",
  urgency: "detail.fields.urgency",
  issue_started_when: "detail.fields.issueStartedWhen",
  issue_description: "detail.fields.issue",
};

export function intakeDetailFieldLabel(
  key: keyof IntakeDetails,
  t: (path: string) => string,
): string {
  return t(DETAIL_FIELD_LABEL_KEYS[key]);
}

export function formatIntakeDetailValue(
  key: keyof IntakeDetails,
  value: string,
  t: (path: string) => string,
): string {
  if (key === "urgency") {
    const translated = t(`textIntake.urgencyOptions.${value}`);
    return translated.startsWith("textIntake.") ? value : translated;
  }
  if (key === "preferred_contact_method") {
    const translated = t(`textIntake.contactMethodOptions.${value}`);
    return translated.startsWith("textIntake.") ? value : translated;
  }
  return value;
}

export function listRequestDataSections(
  details: IntakeDetails,
  t: (path: string) => string,
): RequestDataSection[] {
  return INTAKE_DETAIL_SECTIONS.map((section) => ({
    sectionKey: section.sectionKey,
    title: t(`textIntake.sections.${section.sectionKey}`),
    fields: section.fields.flatMap((key) => {
      const raw = details[key]?.trim() ?? "";
      if (!raw) {
        return [];
      }
      return [
        {
          key,
          label: intakeDetailFieldLabel(key, t),
          value: formatIntakeDetailValue(key, raw, t),
          required: INTAKE_REQUIRED_FIELDS.has(key),
          empty: false,
        },
      ];
    }),
  })).filter((section) => section.fields.length > 0);
}

export function listIntakeDetailFields(
  details: IntakeDetails,
  t: (path: string) => string,
): Array<{ label: string; value: string }> {
  return INTAKE_DETAIL_FIELDS.flatMap((key) => {
    const raw = details[key]?.trim() ?? "";
    if (!raw) {
      return [];
    }
    return [
      {
        label: intakeDetailFieldLabel(key, t),
        value: formatIntakeDetailValue(key, raw, t),
      },
    ];
  });
}
