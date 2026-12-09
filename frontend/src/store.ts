import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type {
  Artifact,
  Asset,
  Attachment,
  ChatEvent,
  Conversation,
  Message,
  ModelInfo,
  Part,
  Settings,
  ToolPart,
} from './types';

export const DEFAULT_SETTINGS: Settings = {
  token: '',
  model: '',
  system: '',
  temperature: 0.7,
  maxTokens: 8192,
  tools: ['create_file', 'create_stl', 'create_zip', 'generate_image', 'text_to_speech'],
  webSearch: false,
  theme: 'dark',
  dir: 'rtl',
};

export function newId(): string {
  return crypto.randomUUID();
}

// The catalogue is provider-sorted, so its first entry is a poor default.
const PREFERRED_MODELS = ['gpt-5.1', 'gpt-4.1', 'gemini-2.5-pro', 'claude-sonnet-4-6'];

export function messageText(message: Message): string {
  if (message.role === 'user') return message.content;
  return (message.parts ?? [])
    .filter((part): part is Extract<Part, { type: 'text' }> => part.type === 'text')
    .map((part) => part.text)
    .join('');
}

type Store = {
  settings: Settings;
  conversations: Conversation[];
  activeId: string | null;
  models: ModelInfo[];
  modelsLoading: boolean;
  modelsError: string | null;
  streaming: boolean;
  artifact: Artifact | null;
  updateSettings: (patch: Partial<Settings>) => void;
  setModels: (models: ModelInfo[]) => void;
  setModelsState: (loading: boolean, error?: string | null) => void;
  newConversation: () => string;
  selectConversation: (id: string) => void;
  deleteConversation: (id: string) => void;
  addUserMessage: (content: string, attachments: Attachment[]) => { conversationId: string; messageId: string };
  startAssistant: (conversationId: string) => string;
  applyEvent: (conversationId: string, messageId: string, event: ChatEvent) => void;
  failMessage: (conversationId: string, messageId: string, message: string) => void;
  addAsset: (conversationId: string, messageId: string, asset: Asset) => void;
  setStreaming: (streaming: boolean) => void;
  setArtifact: (artifact: Artifact | null) => void;
};

function titleFrom(content: string, attachments: Attachment[]): string {
  const source = content.trim() || attachments[0]?.name || 'گفتگوی جدید';
  return source.length > 42 ? `${source.slice(0, 42)}…` : source;
}

export const useStore = create<Store>()(
  persist(
    (set, get) => ({
      settings: DEFAULT_SETTINGS,
      conversations: [],
      activeId: null,
      models: [],
      modelsLoading: false,
      modelsError: null,
      streaming: false,
      artifact: null,

      updateSettings: (patch) => set((state) => ({ settings: { ...state.settings, ...patch } })),

      setModels: (models) => set((state) => {
        if (state.settings.model || models.length === 0) return { models };
        const ids = models.map((model) => String(model.id));
        const preferred = PREFERRED_MODELS.find((id) => ids.includes(id)) ?? ids[0];
        return { models, settings: { ...state.settings, model: preferred } };
      }),

      setModelsState: (loading, error = null) => set({ modelsLoading: loading, modelsError: error }),

      newConversation: () => {
        const conversation: Conversation = {
          id: newId(),
          title: 'گفتگوی جدید',
          messages: [],
          createdAt: Date.now(),
          updatedAt: Date.now(),
        };
        set((state) => ({
          conversations: [conversation, ...state.conversations],
          activeId: conversation.id,
          artifact: null,
        }));
        return conversation.id;
      },

      selectConversation: (id) => set({ activeId: id, artifact: null }),

      deleteConversation: (id) => set((state) => {
        const conversations = state.conversations.filter((item) => item.id !== id);
        const activeId = state.activeId === id ? (conversations[0]?.id ?? null) : state.activeId;
        return { conversations, activeId };
      }),

      addUserMessage: (content, attachments) => {
        const message: Message = {
          id: newId(),
          role: 'user',
          content,
          attachments: attachments.length ? attachments : undefined,
          createdAt: Date.now(),
        };
        let conversationId = get().activeId;
        const exists = get().conversations.some((item) => item.id === conversationId);
        if (!exists) {
          conversationId = newId();
          const conversation: Conversation = {
            id: conversationId,
            title: titleFrom(content, attachments),
            messages: [message],
            createdAt: Date.now(),
            updatedAt: Date.now(),
          };
          set((state) => ({
            conversations: [conversation, ...state.conversations],
            activeId: conversationId,
          }));
        } else {
          set((state) => ({
            conversations: state.conversations.map((item) =>
              item.id === conversationId
                ? {
                    ...item,
                    title: item.messages.length === 0 ? titleFrom(content, attachments) : item.title,
                    messages: [...item.messages, message],
                    updatedAt: Date.now(),
                  }
                : item,
            ),
          }));
        }
        return { conversationId: conversationId!, messageId: message.id };
      },

      startAssistant: (conversationId) => {
        const message: Message = {
          id: newId(),
          role: 'assistant',
          content: '',
          parts: [],
          createdAt: Date.now(),
          model: get().settings.model,
        };
        set((state) => ({
          conversations: state.conversations.map((item) =>
            item.id === conversationId
              ? { ...item, messages: [...item.messages, message], updatedAt: Date.now() }
              : item,
          ),
        }));
        return message.id;
      },

      applyEvent: (conversationId, messageId, event) => set((state) => ({
        conversations: state.conversations.map((conversation) => {
          if (conversation.id !== conversationId) return conversation;
          const messages = conversation.messages.map((message) => {
            if (message.id !== messageId) return message;
            const parts = [...(message.parts ?? [])];
            let usage = message.usage;
            let error = message.error;

            switch (event.type) {
              case 'text':
              case 'reasoning': {
                const last = parts[parts.length - 1];
                if (last && last.type === event.type) {
                  parts[parts.length - 1] = { type: event.type, text: last.text + event.text };
                } else {
                  parts.push({ type: event.type, text: event.text });
                }
                break;
              }
              case 'tool_call': {
                const index = parts.findIndex(
                  (part): part is ToolPart => part.type === 'tool' && part.id === event.id,
                );
                if (index >= 0) {
                  const existing = parts[index] as ToolPart;
                  parts[index] = {
                    ...existing,
                    name: event.name || existing.name,
                    args: event.args ?? existing.args,
                  };
                } else {
                  parts.push({
                    type: 'tool',
                    id: event.id,
                    name: event.name,
                    args: event.args,
                    status: 'running',
                  });
                }
                break;
              }
              case 'tool_result': {
                const index = parts.findIndex(
                  (part): part is ToolPart => part.type === 'tool' && part.id === event.id,
                );
                if (index >= 0) {
                  parts[index] = {
                    ...(parts[index] as ToolPart),
                    status: event.ok ? 'done' : 'error',
                    summary: event.summary,
                  };
                }
                break;
              }
              case 'asset':
                parts.push({ type: 'asset', asset: event.asset });
                break;
              case 'warning':
                parts.push({ type: 'warning', message: event.message });
                break;
              case 'usage': {
                const details = event.usageDetails;
                if (details) {
                  usage = {
                    ...usage,
                    inputTokens: details.inputTokens,
                    outputTokens: details.outputTokens,
                    reasoningTokens: details.reasoningTokens,
                  };
                }
                break;
              }
              case 'usage_total':
                usage = event.usage;
                break;
              case 'error':
                error = event.message;
                break;
              default:
                break;
            }

            return { ...message, parts, usage, error };
          });
          return { ...conversation, messages, updatedAt: Date.now() };
        }),
      })),

      failMessage: (conversationId, messageId, message) => set((state) => ({
        conversations: state.conversations.map((conversation) =>
          conversation.id === conversationId
            ? {
                ...conversation,
                messages: conversation.messages.map((item) =>
                  item.id === messageId ? { ...item, error: message } : item,
                ),
              }
            : conversation,
        ),
      })),

      addAsset: (conversationId, messageId, asset) => set((state) => ({
        conversations: state.conversations.map((conversation) =>
          conversation.id === conversationId
            ? {
                ...conversation,
                messages: conversation.messages.map((item) =>
                  item.id === messageId
                    ? { ...item, parts: [...(item.parts ?? []), { type: 'asset', asset }] }
                    : item,
                ),
              }
            : conversation,
        ),
      })),

      setStreaming: (streaming) => set({ streaming }),

      setArtifact: (artifact) => set({ artifact }),
    }),
    {
      name: 'maghrebi-puter-v3',
      version: 1,
      migrate: (persisted) => {
        const state = persisted as Pick<Store, 'settings' | 'conversations' | 'activeId'>;
        if (state.settings && !state.settings.tools.includes('create_stl')) {
          state.settings.tools = [...state.settings.tools, 'create_stl'];
        }
        return state;
      },
      partialize: (state) => ({
        settings: state.settings,
        conversations: state.conversations,
        activeId: state.activeId,
      }),
    },
  ),
);
