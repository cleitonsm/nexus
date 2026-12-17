import "@angular/compiler";
import { describe, expect, it } from "vitest";

import {
  Assistant,
  ChatMessage,
  Citation,
  Conversation
} from "../../shared/models/nexus.models";
import { conversationsActions } from "./conversations.actions";
import { initialConversationsState, ConversationsState, conversationsReducer } from "./conversations.reducer";
import {
  selectActiveAssistantConversations,
  selectCurrentChatStream,
  selectCurrentCitationsByMessage,
  selectCurrentMessages
} from "./conversations.selectors";
import { initialUiState, uiReducer } from "../ui/ui.reducer";
import { assistantsActions } from "../assistants/assistants.actions";

const assistantConversation = (
  id: string,
  assistantId = "assistant-1"
): Conversation => ({
  id,
  assistant_id: assistantId,
  name: null,
  created_at: "2026-04-30T10:00:00Z",
  updated_at: "2026-04-30T10:00:00Z",
  message_count: 0
});

const chatMessage = (id: string, role: "user" | "assistant"): ChatMessage => ({
  id,
  conversation_id: "conv-1",
  role,
  content: `${role}-${id}`,
  created_at: "2026-04-30T10:00:00Z"
});

const citation = (number: number, sourceName = "politica.pdf"): Citation => ({
  number,
  document_id: "doc-1",
  chunk_id: `doc-1:${number}`,
  source_name: sourceName,
  section_path: "Ferias > Duracao",
  page: 3,
  score: 0.9,
  excerpt: `Trecho ${number}.`
});

const assistant = (id: string): Assistant => ({
  id,
  name: `Assistant ${id}`,
  description: null,
  initial_prompt: null,
  created_at: "2026-04-30T10:00:00Z"
});

describe("conversationsReducer", () => {
  it("stores assistant conversation history without opening a conversation (CT-79, D5)", () => {
    const stateWithAssistant = conversationsReducer(
      initialConversationsState,
      conversationsActions.selectAssistant({ assistantId: "assistant-1" })
    );
    const nextState = conversationsReducer(
      stateWithAssistant,
      conversationsActions.loadAssistantConversationsSuccess({
        assistantId: "assistant-1",
        conversations: [assistantConversation("conv-1"), assistantConversation("conv-2")]
      })
    );

    expect(nextState.conversationHistoryByAssistant["assistant-1"]).toHaveLength(2);
    expect(nextState.currentConversationId).toBeNull();
  });

  it("opens a blank chat when an assistant is selected, even with a previous conversation (CT-79, D5)", () => {
    const state: ConversationsState = {
      ...initialConversationsState,
      activeAssistantId: "assistant-1",
      currentConversationId: "conv-2",
      conversationHistoryByAssistant: {
        "assistant-1": [assistantConversation("conv-1"), assistantConversation("conv-2")]
      },
      selectedConversationByAssistant: { "assistant-1": "conv-2" }
    };

    const nextState = conversationsReducer(
      state,
      conversationsActions.selectAssistant({ assistantId: "assistant-1" })
    );

    expect(nextState.activeAssistantId).toBe("assistant-1");
    expect(nextState.currentConversationId).toBeNull();
  });

  it("keeps the open conversation when the history reloads (CT-79)", () => {
    const state: ConversationsState = {
      ...initialConversationsState,
      activeAssistantId: "assistant-1",
      currentConversationId: "conv-new"
    };

    const nextState = conversationsReducer(
      state,
      conversationsActions.loadAssistantConversationsSuccess({
        assistantId: "assistant-1",
        conversations: [assistantConversation("conv-1")]
      })
    );

    expect(nextState.currentConversationId).toBe("conv-new");
  });

  it("appends user and assistant messages on chat success", () => {
    const state: ConversationsState = {
      ...initialConversationsState,
      currentConversationId: "conv-1",
      messagesByConversation: {
        "conv-1": [chatMessage("msg-1", "user")]
      }
    };
    const nextState = conversationsReducer(
      state,
      conversationsActions.sendChatQuestionSuccess({
        conversationId: "conv-1",
        userMessage: chatMessage("msg-2", "user"),
        assistantMessage: chatMessage("msg-3", "assistant")
      })
    );

    expect(nextState.messagesByConversation["conv-1"]).toHaveLength(3);
    expect(nextState.loading.sendChat).toBe(false);
  });

  it("makes a newly created assistant active with a blank chat", () => {
    const nextState = conversationsReducer(
      { ...initialConversationsState, activeAssistantId: "assistant-9", currentConversationId: "conv-9" },
      assistantsActions.createAssistantSuccess({ assistant: assistant("assistant-1") })
    );
    expect(nextState.activeAssistantId).toBe("assistant-1");
    expect(nextState.currentConversationId).toBeNull();
  });

  it("removes assistant related state when deleting assistant", () => {
    const state: ConversationsState = {
      ...initialConversationsState,
      activeAssistantId: "assistant-1",
      currentConversationId: "conv-1",
      conversationHistoryByAssistant: {
        "assistant-1": [assistantConversation("conv-1")]
      },
      selectedConversationByAssistant: {
        "assistant-1": "conv-1"
      },
      messagesByConversation: {
        "conv-1": [chatMessage("msg-1", "user")]
      }
    };

    const nextState = conversationsReducer(
      state,
      assistantsActions.deleteAssistantSuccess({ assistantId: "assistant-1", fallbackAssistantId: "assistant-2" })
    );

    expect(nextState.activeAssistantId).toBe("assistant-2");
    expect(nextState.currentConversationId).toBeNull();
    expect(nextState.messagesByConversation["conv-1"]).toBeUndefined();
    expect(nextState.conversationHistoryByAssistant["assistant-1"]).toBeUndefined();
    expect(
      conversationsReducer(
        { ...state, activeAssistantId: "assistant-3" },
        assistantsActions.deleteAssistantSuccess({ assistantId: "assistant-1", fallbackAssistantId: "assistant-2" })
      ).activeAssistantId
    ).toBe("assistant-3");
  });

  it("removes deleted conversation from active assistant history", () => {
    const state: ConversationsState = {
      ...initialConversationsState,
      activeAssistantId: "assistant-1",
      currentConversationId: "conv-1",
      conversationHistoryByAssistant: {
        "assistant-1": [assistantConversation("conv-1"), assistantConversation("conv-2")]
      },
      selectedConversationByAssistant: {
        "assistant-1": "conv-1"
      },
      messagesByConversation: {
        "conv-1": [chatMessage("msg-1", "user")]
      },
      loading: { ...initialConversationsState.loading, deleteConversation: true }
    };

    const nextState = conversationsReducer(
      state,
      conversationsActions.deleteConversationSuccess({
        assistantId: "assistant-1",
        conversationId: "conv-1"
      })
    );

    expect(nextState.conversationHistoryByAssistant["assistant-1"]).toHaveLength(1);
    expect(nextState.currentConversationId).toBe("conv-2");
    expect(nextState.messagesByConversation["conv-1"]).toBeUndefined();
    expect(nextState.loading.deleteConversation).toBe(false);
  });
});

describe("home assistants (CT-128, SPEC-016)", () => {
  it("applies the default as a blank chat (D5)", () => {
    const state = conversationsReducer(
      { ...initialConversationsState, activeAssistantId: "a", currentConversationId: "c1" },
      conversationsActions.applyDefaultAssistant({ assistantId: "b" })
    );
    expect(state.activeAssistantId).toBe("b");
    expect(state.currentConversationId).toBeNull();
  });
});

describe("conversationsSelectors", () => {
  it("returns current conversation messages", () => {
    const state = {
      conversations: {
        ...initialConversationsState,
        currentConversationId: "conv-1",
        messagesByConversation: {
          "conv-1": [chatMessage("msg-1", "user"), chatMessage("msg-2", "assistant")]
        }
      }
    };

    expect(selectCurrentMessages(state)).toHaveLength(2);
  });

  it("returns active assistant conversation list", () => {
    const state = {
      conversations: {
        ...initialConversationsState,
        activeAssistantId: "assistant-1",
        conversationHistoryByAssistant: {
          "assistant-1": [assistantConversation("conv-1"), assistantConversation("conv-2")]
        }
      }
    };

    expect(selectActiveAssistantConversations(state)).toHaveLength(2);
  });
});

// CT-21 (SPEC-20261007-003): o reducer armazena as fontes e o seletor as expoe.
describe("citations", () => {
  const answered: ChatMessage = {
    ...chatMessage("msg-2", "assistant"),
    citations: [citation(2), citation(1)]
  };

  it("stores the sources returned with a chat answer", () => {
    const nextState = conversationsReducer(
      { ...initialConversationsState, currentConversationId: "conv-1" },
      conversationsActions.sendChatQuestionSuccess({
        conversationId: "conv-1",
        userMessage: chatMessage("msg-1", "user"),
        assistantMessage: answered
      })
    );

    const [, stored] = nextState.messagesByConversation["conv-1"];
    expect(stored.citations).toHaveLength(2);
    expect(stored.citations?.[0].source_name).toBe("politica.pdf");
  });

  it("stores the sources of a loaded conversation", () => {
    const nextState = conversationsReducer(
      initialConversationsState,
      conversationsActions.loadConversationSuccess({
        conversationId: "conv-1",
        messages: [chatMessage("msg-1", "user"), answered]
      })
    );

    expect(nextState.messagesByConversation["conv-1"][1].citations).toHaveLength(2);
  });

  it("exposes the sources by message, ordered by number", () => {
    const state = {
      conversations: {
        ...initialConversationsState,
        currentConversationId: "conv-1",
        messagesByConversation: {
          "conv-1": [chatMessage("msg-1", "user"), answered],
          "conv-2": [{ ...answered, id: "msg-9" }]
        }
      }
    };

    const byMessage = selectCurrentCitationsByMessage(state);

    expect(Object.keys(byMessage)).toEqual(["msg-2"]);
    expect(byMessage["msg-2"].map((item) => item.number)).toEqual([1, 2]);
  });

  it("exposes nothing for answers without sources", () => {
    const state = {
      conversations: {
        ...initialConversationsState,
        currentConversationId: "conv-1",
        messagesByConversation: {
          "conv-1": [
            chatMessage("msg-1", "user"),
            { ...chatMessage("msg-2", "assistant"), citations: [] },
            chatMessage("msg-3", "assistant")
          ]
        }
      }
    };

    expect(selectCurrentCitationsByMessage(state)).toEqual({});
  });
});

describe("chat streaming and feedback (SPEC-006)", () => {
  const withConversation = (): ConversationsState => ({
    ...initialConversationsState,
    currentConversationId: "conv-1"
  });

  it("shows the question at once and accumulates the streamed text (RF-58)", () => {
    let state = conversationsReducer(
      withConversation(),
      conversationsActions.sendChatQuestion({
        assistantId: "assistant-1",
        conversationId: "conv-1",
        question: "Quanto duram as ferias?",
        topK: 4
      })
    );
    state = conversationsReducer(
      state,
      conversationsActions.chatStreamStarted({ conversationId: "conv-1", question: "Quanto duram as ferias?" })
    );
    state = conversationsReducer(state, conversationsActions.chatStreamDelta({ text: "Trinta " }));
    state = conversationsReducer(state, conversationsActions.chatStreamDelta({ text: "dias [1]." }));
    expect(state.chatStream).toEqual({
      conversationId: "conv-1",
      question: "Quanto duram as ferias?",
      text: "Trinta dias [1]."
    });
    expect(state.loading.sendChat).toBe(true);
  });

  it("replaces the streamed text with the fallback", () => {
    let state = conversationsReducer(
      withConversation(),
      conversationsActions.chatStreamStarted({ conversationId: "conv-1", question: "Pergunta" })
    );
    state = conversationsReducer(state, conversationsActions.chatStreamDelta({ text: "Texto sem fonte" }));
    state = conversationsReducer(state, conversationsActions.chatStreamReplace({ text: "Nao encontrei contexto" }));
    expect(state.chatStream?.text).toBe("Nao encontrei contexto");
  });

  it("swaps the streaming bubble for the stored messages when done", () => {
    let state = conversationsReducer(
      withConversation(),
      conversationsActions.chatStreamStarted({ conversationId: "conv-1", question: "Pergunta" })
    );
    state = conversationsReducer(
      state,
      conversationsActions.sendChatQuestionSuccess({
        conversationId: "conv-1",
        userMessage: chatMessage("m-1", "user"),
        assistantMessage: chatMessage("m-2", "assistant")
      })
    );
    expect(state.chatStream).toBeNull();
    expect(state.messagesByConversation["conv-1"]).toHaveLength(2);
  });

  it("clears the streaming bubble and keeps the error on failure (RN-32)", () => {
    let state = conversationsReducer(
      withConversation(),
      conversationsActions.chatStreamStarted({ conversationId: "conv-1", question: "Pergunta" })
    );
    state = conversationsReducer(
      state,
      conversationsActions.sendChatQuestionFailure({ error: "Você atingiu o limite de 20 perguntas por minuto." })
    );
    expect(state.chatStream).toBeNull();
    expect(
      uiReducer(
        initialUiState,
        conversationsActions.sendChatQuestionFailure({ error: "Você atingiu o limite de 20 perguntas por minuto." })
      ).error
    ).toContain("limite");
  });

  it("selects the stream only for the current or a new conversation", () => {
    const state = conversationsReducer(
      withConversation(),
      conversationsActions.chatStreamStarted({ conversationId: "conv-2", question: "Outra" })
    );
    expect(selectCurrentChatStream.projector(state)).toBeNull();
    const fresh = conversationsReducer(
      withConversation(),
      conversationsActions.chatStreamStarted({ conversationId: null, question: "Nova" })
    );
    expect(selectCurrentChatStream.projector(fresh)?.question).toBe("Nova");
  });

  it("tracks the rating of each answer and its failure (RF-61)", () => {
    let state = conversationsReducer(
      initialConversationsState,
      conversationsActions.submitFeedback({ messageId: "m-2", rating: "nao_util", comment: "faltou" })
    );
    expect(state.feedbackByMessage["m-2"]).toEqual({ rating: "nao_util", sending: true, error: null });
    state = conversationsReducer(
      state,
      conversationsActions.submitFeedbackFailure({ messageId: "m-2", error: "message not found" })
    );
    expect(state.feedbackByMessage["m-2"]).toEqual({
      rating: "nao_util",
      sending: false,
      error: "message not found"
    });
  });
});

describe("chat stream cancellation (SPEC-006 D13)", () => {
  it("clears the streaming bubble and the waiting state", () => {
    let state = conversationsReducer(
      initialConversationsState,
      conversationsActions.sendChatQuestion({
        assistantId: "assistant-1",
        conversationId: "conv-1",
        question: "Pergunta",
        topK: 4
      })
    );
    state = conversationsReducer(
      state,
      conversationsActions.chatStreamStarted({ conversationId: "conv-1", question: "Pergunta" })
    );
    state = conversationsReducer(state, conversationsActions.chatStreamCancelled());
    expect(state.chatStream).toBeNull();
    expect(state.loading.sendChat).toBe(false);
    expect(uiReducer(initialUiState, conversationsActions.chatStreamCancelled()).error).toBeNull();
  });
});
