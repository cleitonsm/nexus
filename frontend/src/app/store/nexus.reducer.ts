import { createReducer, on } from "@ngrx/store";

import {
  Assistant,
  AuditEvent,
  ChatMessage,
  ChatStreamState,
  Conversation,
  ConversationDetail,
  DocumentAccess,
  FeedbackRating,
  IndexStatus,
  MessageFeedback,
  UsageLimits,
  UsageReport
} from "../shared/models/nexus.models";
import { nexusActions } from "./nexus.actions";

export const nexusFeatureKey = "nexus";

export interface NexusState {
  assistants: Assistant[];
  activeAssistantId: string | null;
  conversationHistoryByAssistant: Record<string, Conversation[]>;
  selectedConversationByAssistant: Record<string, string | null>;
  currentConversationId: string | null;
  messagesByConversation: Record<string, ChatMessage[]>;
  /** Grupos do Keycloak (PC-D6); ``null`` quando a lista nao esta disponivel. */
  availableGroups: string[] | null;
  createAssistantModalOpen: boolean;
  inferAssistantError: string | null;
  /** Resposta em streaming em andamento (RF-58). */
  chatStream: ChatStreamState | null;
  /** Avaliacao enviada nesta sessao, por mensagem (RF-61). */
  feedbackByMessage: Record<string, MessageFeedbackState>;
  loading: {
    assistants: boolean;
    createAssistant: boolean;
    updateAssistant: boolean;
    deleteAssistant: boolean;
    createConversation: boolean;
    deleteConversation: boolean;
    sendChat: boolean;
    inferAssistant: boolean;
    assistantGroups: boolean;
  };
}

export interface MessageFeedbackState {
  rating: FeedbackRating;
  sending: boolean;
  error: string | null;
}

export const initialNexusState: NexusState = {
  assistants: [],
  activeAssistantId: null,
  conversationHistoryByAssistant: {},
  selectedConversationByAssistant: {},
  currentConversationId: null,
  messagesByConversation: {},
  availableGroups: null,
  createAssistantModalOpen: false,
  inferAssistantError: null,
  chatStream: null,
  feedbackByMessage: {},
  loading: {
    assistants: false,
    createAssistant: false,
    updateAssistant: false,
    deleteAssistant: false,
    createConversation: false,
    deleteConversation: false,
    sendChat: false,
    inferAssistant: false,
    assistantGroups: false
  }
};

export const nexusReducer = createReducer(
  initialNexusState,
  on(nexusActions.openCreateAssistantModal, (state) => ({
    ...state,
    createAssistantModalOpen: true
  })),
  on(nexusActions.closeCreateAssistantModal, (state) => ({
    ...state,
    createAssistantModalOpen: false
  })),

  on(nexusActions.loadAssistants, (state) => ({
    ...state,
    loading: { ...state.loading, assistants: true }
  })),
  on(nexusActions.loadAssistantsSuccess, (state, { assistants }) => ({
    ...state,
    assistants,
    loading: { ...state.loading, assistants: false }
  })),
  on(nexusActions.loadAssistantsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, assistants: false }
  })),

  on(nexusActions.createAssistant, (state) => ({
    ...state,
    loading: { ...state.loading, createAssistant: true }
  })),
  on(nexusActions.createAssistantSuccess, (state, { assistant }) => ({
    ...state,
    assistants: [assistant, ...state.assistants],
    activeAssistantId: assistant.id,
    currentConversationId: null,
    loading: { ...state.loading, createAssistant: false }
  })),
  on(nexusActions.createAssistantFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, createAssistant: false }
  })),
  on(nexusActions.updateAssistant, (state) => ({
    ...state,
    loading: { ...state.loading, updateAssistant: true }
  })),
  // SPEC-017 (RF-110): trocar o item atualiza barra lateral, cartoes e modal.
  on(nexusActions.updateAssistantSuccess, (state, { assistant }) => ({
    ...state,
    assistants: state.assistants.map((item) => (item.id === assistant.id ? assistant : item)),
    loading: { ...state.loading, updateAssistant: false }
  })),
  on(nexusActions.updateAssistantFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, updateAssistant: false }
  })),
  on(nexusActions.deleteAssistant, (state) => ({
    ...state,
    loading: { ...state.loading, deleteAssistant: true }
  })),
  on(nexusActions.deleteAssistantSuccess, (state, { assistantId }) => {
    const remainingAssistants = state.assistants.filter((assistant) => assistant.id !== assistantId);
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
        ? remainingAssistants[0]?.id ?? null
        : state.activeAssistantId;
    const nextConversationId = nextActiveAssistantId
      ? selectedConversationByAssistant[nextActiveAssistantId] ??
        conversationHistoryByAssistant[nextActiveAssistantId]?.[0]?.id ??
        null
      : null;

    return {
      ...state,
      assistants: remainingAssistants,
      activeAssistantId: nextActiveAssistantId,
      conversationHistoryByAssistant,
      selectedConversationByAssistant,
      currentConversationId: nextConversationId,
      messagesByConversation,
      loading: { ...state.loading, deleteAssistant: false }
    };
  }),
  on(nexusActions.deleteAssistantFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, deleteAssistant: false }
  })),

  // SPEC-010 (D5): selecionar um assistente abre o chat em branco; as recentes
  // ficam na barra lateral e a primeira pergunta cria a conversa.
  on(nexusActions.selectAssistant, (state, { assistantId }) => ({
    ...state,
    activeAssistantId: assistantId,
    currentConversationId: null
  })),

  // SPEC-016 (D5): mesmo efeito de selecionar, sem passar pela navegacao.
  on(nexusActions.applyDefaultAssistant, (state, { assistantId }) => ({
    ...state,
    activeAssistantId: assistantId,
    currentConversationId: null
  })),

  on(nexusActions.createConversation, (state) => ({
    ...state,
    loading: { ...state.loading, createConversation: true }
  })),
  on(nexusActions.createConversationSuccess, (state, { assistantId, conversation }) => {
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
  on(nexusActions.createConversationFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, createConversation: false }
  })),
  on(nexusActions.loadAssistantConversations, (state) => ({
    ...state
  })),
  // SPEC-010 (D5): recarregar as recentes nao abre nem troca a conversa atual.
  // Assim a lista que chega depois de uma conversa recem-criada nao a fecha.
  on(nexusActions.loadAssistantConversationsSuccess, (state, { assistantId, conversations }) => ({
    ...state,
    conversationHistoryByAssistant: {
      ...state.conversationHistoryByAssistant,
      [assistantId]: conversations
    }
  })),
  on(nexusActions.loadAssistantConversationsFailure, (state, { error }) => ({
    ...state
  })),
  on(nexusActions.selectConversation, (state, { conversationId }) => {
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
  on(nexusActions.deleteConversation, (state) => ({
    ...state,
    loading: { ...state.loading, deleteConversation: true }
  })),
  on(nexusActions.deleteConversationSuccess, (state, { assistantId, conversationId }) => {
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
  on(nexusActions.deleteConversationFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, deleteConversation: false }
  })),

  on(nexusActions.loadConversationSuccess, (state, { conversationId, messages }) => ({
    ...state,
    messagesByConversation: {
      ...state.messagesByConversation,
      [conversationId]: messages
    }
  })),
  on(nexusActions.loadConversationFailure, (state, { error }) => ({
    ...state
  })),

  on(nexusActions.sendChatQuestion, (state) => ({
    ...state,
    loading: { ...state.loading, sendChat: true }
  })),
  on(nexusActions.inferAssistantAndSend, (state) => ({
    ...state,
    inferAssistantError: null,
    loading: { ...state.loading, inferAssistant: true }
  })),
  on(nexusActions.inferAssistantAndSendSuccess, (state, { assistantId }) => ({
    ...state,
    activeAssistantId: assistantId,
    inferAssistantError: null,
    loading: { ...state.loading, inferAssistant: false }
  })),
  on(nexusActions.inferAssistantAndSendFailure, (state, { error }) => ({
    ...state,
    inferAssistantError: error,
    loading: { ...state.loading, inferAssistant: false }
  })),
  on(nexusActions.clearInferAssistantError, (state) => ({
    ...state,
    inferAssistantError: null
  })),
  on(
    nexusActions.sendChatQuestionSuccess,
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
  on(nexusActions.sendChatQuestionFailure, (state, { error }) => ({
    ...state,
    chatStream: null,
    loading: { ...state.loading, sendChat: false }
  })),
  on(nexusActions.chatStreamStarted, (state, { conversationId, question }) => ({
    ...state,
    chatStream: { conversationId, question, text: "" }
  })),
  on(nexusActions.chatStreamDelta, (state, { text }) =>
    state.chatStream
      ? { ...state, chatStream: { ...state.chatStream, text: state.chatStream.text + text } }
      : state
  ),
  on(nexusActions.chatStreamCancelled, (state) => ({
    ...state,
    chatStream: null,
    loading: { ...state.loading, sendChat: false }
  })),
  on(nexusActions.chatStreamReplace, (state, { text }) =>
    state.chatStream ? { ...state, chatStream: { ...state.chatStream, text } } : state
  ),

  on(nexusActions.submitFeedback, (state, { messageId, rating }) => ({
    ...state,
    feedbackByMessage: {
      ...state.feedbackByMessage,
      [messageId]: { rating, sending: true, error: null }
    }
  })),
  on(nexusActions.submitFeedbackSuccess, (state, { feedback }) => ({
    ...state,
    feedbackByMessage: {
      ...state.feedbackByMessage,
      [feedback.message_id]: { rating: feedback.rating, sending: false, error: null }
    }
  })),
  on(nexusActions.submitFeedbackFailure, (state, { messageId, error }) => {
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
  }),

  on(nexusActions.setAssistantGroups, (state) => ({
    ...state,
    loading: { ...state.loading, assistantGroups: true }
  })),
  on(nexusActions.setAssistantGroupsSuccess, (state, { assistantId, groups }) => ({
    ...state,
    assistants: state.assistants.map((assistant) =>
      assistant.id === assistantId ? { ...assistant, groups } : assistant
    ),
    loading: { ...state.loading, assistantGroups: false }
  })),
  on(nexusActions.setAssistantGroupsFailure, (state, { error }) => ({
    ...state,
    loading: { ...state.loading, assistantGroups: false }
  })),

  on(nexusActions.loadAvailableGroupsSuccess, (state, { groups }) => ({
    ...state,
    availableGroups: groups
  })),
  on(nexusActions.loadAvailableGroupsFailure, (state) => ({
    ...state,
    availableGroups: null
  }))
);
