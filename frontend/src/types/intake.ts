export type Channel = "text" | "voice";
export type RequestStatus = "open" | "completed";

export type IntakeDetails = {
  customer_name?: string;
  company_name?: string;
  city_or_region?: string;
  contact?: string;
  preferred_contact_method?: string;
  callback_time?: string;
  account_or_order_id?: string;
  product_or_service?: string;
  urgency?: string;
  issue_started_when?: string;
  issue_description?: string;
};

export type ContactMethod = "phone" | "email" | "messenger" | "any";
export type IntakeUrgency = "normal" | "urgent";

export type TextIntakeCreate = {
  customer_name: string;
  contact: string;
  issue_description: string;
  company_name?: string;
  city_or_region?: string;
  preferred_contact_method?: ContactMethod;
  callback_time?: string;
  account_or_order_id?: string;
  product_or_service?: string;
  urgency?: IntakeUrgency;
  issue_started_when?: string;
  notes?: string;
  locale?: string;
  files?: File[];
};

export type IntakePreview = {
  channel: Channel;
  request_type: string;
  summary: string;
  details: IntakeDetails;
  needs_human: boolean;
  analysis_provider: string;
};

export type IntakeResult = IntakePreview & {
  id?: string;
};

export type IntakeRequestListItem = {
  id: string;
  channel: Channel;
  request_type: string;
  summary: string;
  details?: IntakeDetails;
  needs_human: boolean;
  status: RequestStatus;
  attachment_count: number;
  created_at: string;
};

export type VoiceTurn = {
  role: "bot" | "user";
  message: string;
  created_at: string;
  step_key?: string | null;
};

export type IntakeAttachment = {
  id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  is_image: boolean;
  download_url: string;
  created_at: string;
};

export type IntakeRequestDetail = {
  id: string;
  channel: Channel;
  request_type: string;
  summary: string;
  details: IntakeDetails;
  needs_human: boolean;
  status: RequestStatus;
  analysis_provider: string;
  source_payload: Record<string, unknown>;
  voice_session_id?: string | null;
  voice_turns: VoiceTurn[];
  attachments: IntakeAttachment[];
  created_at: string;
};
