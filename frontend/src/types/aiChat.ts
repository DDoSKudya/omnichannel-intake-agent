import type { IntakeAttachment, IntakePreview, IntakeRequestDetail } from "@/types/intake";

export type DialogueStep =
  | "llm"
  | "ask_name"
  | "ask_contact"
  | "ask_issue"
  | "ask_callback"
  | "done";

export type AiChatSessionCreateResponse = {
  session_id: string;
  status: "active";
  bot_message: string;
  step: DialogueStep;
};

export type AiChatSessionReplyResponse = {
  session_id: string;
  status: "active" | "pending_confirm" | "completed";
  done: boolean;
  user_message?: string | null;
  bot_message?: string | null;
  step?: DialogueStep | null;
  intake_preview?: IntakePreview | null;
  intake_request?: IntakeRequestDetail | null;
  user_attachments?: IntakeAttachment[];
};

export type AiChatSessionConfirmResponse = {
  session_id: string;
  status: "completed";
  intake_request: IntakeRequestDetail;
};

export type AiChatSessionListItem = {
  session_id: string;
  status: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export type AiChatSessionDetail = {
  session_id: string;
  status: string;
  current_step: string;
  collected_data: Record<string, string>;
  intake_request_id: string | null;
  intake_preview?: IntakePreview | null;
  turns: Array<{
    role: "bot" | "user";
    message: string;
    created_at: string;
    step_key?: string | null;
    attachments?: IntakeAttachment[];
  }>;
  created_at: string;
  completed_at: string | null;
};

export type ChatTurn = {
  id: string;
  role: "bot" | "user";
  message: string;
  detected_language?: "ru" | "en" | null;
  attachments?: IntakeAttachment[];
};

export type AiChatReplyPayload = {
  message: string;
  detected_language?: "ru" | "en" | null;
};
