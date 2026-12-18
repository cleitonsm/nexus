import { createActionGroup, emptyProps, props } from "@ngrx/store";

import {
  AuditEvent,
  AuditFilters,
  Conversation,
  ConversationDetail,
  FeedbackReview,
  MessageFeedback,
  UsageLimits,
  UsageReport
} from "../../shared/models/nexus.models";

/** Telas administrativas: auditoria, consumo, conversas arquivadas e avaliações do curador (fatia propria desde a SPEC-022). */
export const adminActions = createActionGroup({
  source: "Admin",
  events: {
    "Load Curator Feedback": props<{ status: string; assistantId: string | null }>(),
    "Load Curator Feedback Success": props<{ items: MessageFeedback[] }>(),
    "Load Curator Feedback Failure": props<{ error: string }>(),
    "Review Feedback": props<{ feedbackId: string; review: FeedbackReview }>(),
    "Review Feedback Success": props<{ feedback: MessageFeedback }>(),
    "Review Feedback Failure": props<{ error: string }>(),
    "Export Feedback": props<{ assistantId: string }>(),
    "Export Feedback Success": emptyProps(),
    "Export Feedback Failure": props<{ error: string }>(),
    "Load Usage Report": props<{ from: string | null; to: string | null }>(),
    "Load Usage Report Success": props<{ report: UsageReport }>(),
    "Load Usage Report Failure": props<{ error: string }>(),
    "Load Usage Limits": emptyProps(),
    "Load Usage Limits Success": props<{ limits: UsageLimits }>(),
    "Load Usage Limits Failure": props<{ error: string }>(),
    "Save Usage Limits": props<{ limits: UsageLimits }>(),
    "Save Usage Limits Success": props<{ limits: UsageLimits }>(),
    "Save Usage Limits Failure": props<{ error: string }>(),
    "Load Archived Conversations": emptyProps(),
    "Load Archived Conversations Success": props<{ conversations: Conversation[] }>(),
    "Load Archived Conversations Failure": props<{ error: string }>(),
    "Open Archived Conversation": props<{ conversationId: string }>(),
    "Open Archived Conversation Success": props<{ conversation: ConversationDetail }>(),
    "Open Archived Conversation Failure": props<{ error: string }>(),
    "Close Archived Conversation": emptyProps(),
    "Delete Archived Conversation": props<{ conversationId: string }>(),
    "Delete Archived Conversation Success": props<{ conversationId: string }>(),
    "Delete Archived Conversation Failure": props<{ error: string }>(),
    "Load Audit Events": props<{ filters: AuditFilters }>(),
    "Load Audit Events Success": props<{ events: AuditEvent[] }>(),
    "Load Audit Events Failure": props<{ error: string }>()
  }
});
