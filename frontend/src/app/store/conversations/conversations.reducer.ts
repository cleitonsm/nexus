import { createReducer, on } from "@ngrx/store";

import {
  ChatMessage,
  ChatStreamState,
  Conversation,
  FeedbackRating
} from "../../shared/models/nexus.models";
import { assistantsActions } from "../assistants/assistants.actions";
import { conversationsActions } from "./conversations.actions";

export const conversationsFeatureKey = "conversations";

export interface ConversationsState {
  activeAssistantId: string | null;
  conversationHistoryByAssistant: Record<string, Conversation[]>;
  selectedConversationByAssistant: Record<string, string | null>;
  currentConversationId: string | null;
  messagesByConversation: Record<string, ChatMessage[]>;
  inferAssistantError: string | null;
  /** Resposta em streaming em andamento (RF-58). */
  chatStream: ChatStreamState | null;
  /** Avaliacao enviada nesta sessao, por mensagem (RF-61). */
  feedbackByMessage: Record<string, MessageFeedbackState>;
  loading: {
    createConversation: boolean;
    deleteConversation: boolean;
    sendChat: boolean;
    inferAssistant: boolean;
  };
}

export interface MessageFeedbackState {
  rating: FeedbackRating;
  sending: boolean;
  error: string | null;
}

export const initialConversationsState: ConversationsState = {
  activeAssistantId: null,
  conversationHistoryByAssistant: {},
  selectedConversationByAssistant: {},
  currentConversationId: null,
  messagesByConversation: {},
  inferAssistantError: null,
  chatStream: null,
  feedbackByMessage: {},
  loading: {
    createConversation: false,
    deleteConversation: false,
    sendChat: false,
    inferAssistant: false
  }
};

export const conversationsReducer = createReducer(
  initialConversationsState,
  // Criar um assistente o torna ativo, com o chat em branco.
  on(assistantsActions.createAssistantSuccess, (state, { assistant }) => ({
    ...state,
    activeAssistantId: assistant.id,
    currentConversationId: null
  })),
  // Excluir um assistente leva as conversas dele; se era o ativo, o primeiro dos
  // que sobram assume (SPEC-022: a lista vem no evento).
  on(assistantsActions.deleteAssistantSuccess, (state, { assistantId, fallbackAssistantId }) => {
    const {
      [assistantId]: _removedConversations,
      ...conversationHistoryByAssistant
    } = state.conversationHistoryByAssistant;
    const {
      [assistantId]: _removedSelectedConversation,
      ...selectedConversationByAssistant
    } = state.selectedConversationByAssistant;
    const removedConversationIds = new Set(
      state.conversationHistoryByAssistant[assistantId]?.map((conversation) => conversation.id) ?? []
    );
    const messagesByConversation = Object.fromEntries(
      Object.entries(state.messagesByConversation).filter(
        ([conversationId]) => !removedConversationIds.has(conversationId)
      )
    );
    const nextActiveAssistantId =
      state.activeAssistantId === assistantId
        ? fallbackAssistantId
        : state.activeAssistantId;
    const nextConversationId = nextActiveAssistantId
      ? selectedConversationByAssistant[nextActiveAssistantId] ??
        conversationHistoryByAssistant[nextActiveAssistantId]?.[0]?.id ??
        null
      : null;

    return {
      ...state,
      activeAssistantId: nextActiveAssistantId,
      conversationHistoryByAssistant,
      selectedConversationByAssistant,
      currentConversationId: nextConversationId,
      messagesByConversation
    };
  }),
  on(conversationsActions.selectAssistant, (state, { assistantId }) => ({
    ...state,
    activeAssistantId: assistantId,
    currentConversationId: null
  })),

  // SPEC-016 (D5): mesmo efeito de selecionar, sem passar pela navegacao.
  on(conversationsActions.applyDefaultAssistant, (state, { assistantId }) => ({
    ...state,
    activeAssistantId: assistantId,
    currentConversationId: null
  })),

  on(conversationsActions.createConversation, (state) => ({
    ...state,
    loading: { ...state.loading, createConversation: true }
  })),
  on(conversationsActions.createConversationSuccess, (state, { assistantId, conversation }) => {
    const existing = state.conversationHistoryByAssistant[assistantId] ?? [];
    return {
      ...state,
      conversationHistoryByAssistant: {
        ...state.conversationHistoryByAssistant,
        [assistantId]: [conversation, ...existing.filter((item) => item.id !== conversation.id)]
      },
      selectedConversationByAssistant: {
        ...state.selectedConversationByAssistant,
        [assistantId]: conversation.id
      },
      currentConversationId:
        state.activeAssistantId === assistantId ? conversation.id : state.currentConversationId,
      loading: { ...state.loading, createConversation: false }
    };
  }),
  on(conversationsActions.createConversationFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, createConversation: false }
  })),
  on(conversationsActions.loadAssistantConversations, (state) => ({
    ...state
  })),
  // SPEC-010 (D5): recarregar as recentes nao abre nem troca a conversa atual.
  // Assim a lista que chega depois de uma conversa recem-criada nao a fecha.
  on(conversationsActions.loadAssistantConversationsSuccess, (state, { assistantId, conversations }) => ({
    ...state,
    conversationHistoryByAssistant: {
      ...state.conversationHistoryByAssistant,
      [assistantId]: conversations
    }
  })),
  on(conversationsActions.loadAssistantConversationsFailure, (state, { error }) => ({
    ...state
  })),
  on(conversationsActions.selectConversation, (state, { conversationId }) => {
    if (!state.activeAssistantId) {
      return state;
    }
    return {
      ...state,
      currentConversationId: conversationId,
      selectedConversationByAssistant: {
        ...state.selectedConversationByAssistant,
        [state.activeAssistantId]: conversationId
      }
    };
  }),
  on(conversationsActions.deleteConversation, (state) => ({
    ...state,
    loading: { ...state.loading, deleteConversation: true }
  })),
  on(conversationsActions.deleteConversationSuccess, (state, { assistantId, conversationId }) => {
    const remainingConversations = (state.conversationHistoryByAssistant[assistantId] ?? []).filter(
      (conversation) => conversation.id !== conversationId
    );
    const nextConversationId =
      state.currentConversationId === conversationId
        ? remainingConversations[0]?.id ?? null
        : state.currentConversationId;
    const {
      [conversationId]: _removedMessages,
      ...messagesByConversation
    } = state.messagesByConversation;

    return {
      ...state,
      conversationHistoryByAssistant: {
        ...state.conversationHistoryByAssistant,
        [assistantId]: remainingConversations
      },
      selectedConversationByAssistant: {
        ...state.selectedConversationByAssistant,
        [assistantId]:
          state.selectedConversationByAssistant[assistantId] === conversationId
            ? remainingConversations[0]?.id ?? null
            : state.selectedConversationByAssistant[assistantId] ?? null
      },
      currentConversationId: nextConversationId,
      messagesByConversation,
      loading: { ...state.loading, deleteConversation: false }
    };
  }),
  on(conversationsActions.deleteConversationFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, deleteConversation: false }
  })),

  on(conversationsActions.loadConversationSuccess, (state, { conversationId, messages }) => ({
    ...state,
    messagesByConversation: {
      ...state.messagesByConversation,
      [conversationId]: messages
    }
  })),
  on(conversationsActions.loadConversationFailure, (state, { error }) => ({
    ...state
  })),

  on(conversationsActions.sendChatQuestion, (state) => ({
    ...state,
    loading: { ...state.loading, sendChat: true }
  })),
  on(conversationsActions.inferAssistantAndSend, (state) => ({
    ...state,
    inferAssistantError: null,
    loading: { ...state.loading, inferAssistant: true }
  })),
  on(conversationsActions.inferAssistantAndSendSuccess, (state, { assistantId }) => ({
    ...state,
    activeAssistantId: assistantId,
    inferAssistantError: null,
    loading: { ...state.loading, inferAssistant: false }
  })),
  on(conversationsActions.inferAssistantAndSendFailure, (state, { error }) => ({
    ...state,
    inferAssistantError: error,
    loading: { ...state.loading, inferAssistant: false }
  })),
  on(conversationsActions.clearInferAssistantError, (state) => ({
    ...state,
    inferAssistantError: null
  })),
  on(
    conversationsActions.sendChatQuestionSuccess,
    (state, { conversationId, userMessage, assistantMessage }) => {
      const existingMessages = state.messagesByConversation[conversationId] ?? [];
      const conversationHistoryByAssistant = Object.fromEntries(
        Object.entries(state.conversationHistoryByAssistant).map(([assistantId, conversations]) => [
          assistantId,
          conversations.map((conv) => {
            if (conv.id === conversationId && !conv.name) {
              const raw = userMessage.content.trim();
              const name = raw.length > 100 ? raw.slice(0, 97) + "..." : raw;
              return { ...conv, name };
            }
            return conv;
          })
        ])
      );
      return {
        ...state,
        conversationHistoryByAssistant,
        messagesByConversation: {
          ...state.messagesByConversation,
          [conversationId]: [...existingMessages, userMessage, assistantMessage]
        },
        chatStream: null,
        loading: { ...state.loading, sendChat: false }
      };
    }
  ),
  on(conversationsActions.sendChatQuestionFailure, (state, { error }) => ({
    ...state,
    chatStream: null,
    loading: { ...state.loading, sendChat: false }
  })),
  on(conversationsActions.chatStreamStarted, (state, { conversationId, question }) => ({
    ...state,
    chatStream: { conversationId, question, text: "" }
  })),
  on(conversationsActions.chatStreamDelta, (state, { text }) =>
    state.chatStream
      ? { ...state, chatStream: { ...state.chatStream, text: state.chatStream.text + text } }
      : state
  ),
  on(conversationsActions.chatStreamCancelled, (state) => ({
    ...state,
    chatStream: null,
    loading: { ...state.loading, sendChat: false }
  })),
  on(conversationsActions.chatStreamReplace, (state, { text }) =>
    state.chatStream ? { ...state, chatStream: { ...state.chatStream, text } } : state
  ),

  on(conversationsActions.submitFeedback, (state, { messageId, rating }) => ({
    ...state,
    feedbackByMessage: {
      ...state.feedbackByMessage,
      [messageId]: { rating, sending: true, error: null }
    }
  })),
  on(conversationsActions.submitFeedbackSuccess, (state, { feedback }) => ({
    ...state,
    feedbackByMessage: {
      ...state.feedbackByMessage,
      [feedback.message_id]: { rating: feedback.rating, sending: false, error: null }
    }
  })),
  on(conversationsActions.submitFeedbackFailure, (state, { messageId, error }) => {
    const current = state.feedbackByMessage[messageId];
    if (!current) {
      return state;
    }
    return {
      ...state,
      feedbackByMessage: {
        ...state.feedbackByMessage,
        [messageId]: { ...current, sending: false, error }
      }
    };
  })
);
