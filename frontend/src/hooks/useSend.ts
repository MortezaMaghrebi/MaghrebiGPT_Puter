import { useCallback, useRef } from 'react';
import { streamChat } from '../api';
import { messageText, useStore } from '../store';
import type { Attachment } from '../types';

export function useSend() {
  const abortRef = useRef<AbortController | null>(null);

  const send = useCallback(async (text: string, attachments: Attachment[]) => {
    const state = useStore.getState();
    if (state.streaming || !state.settings.model) return;

    const { settings } = state;
    const { conversationId } = state.addUserMessage(text, attachments);
    const assistantId = useStore.getState().startAssistant(conversationId);

    const conversation = useStore
      .getState()
      .conversations.find((item) => item.id === conversationId);
    const history = (conversation?.messages ?? []).filter((message) => message.id !== assistantId);
    const messages = history
      .map((message) => ({
        role: message.role,
        content: messageText(message),
        attachments: message.attachments?.map((attachment) => attachment.id),
      }));

    const controller = new AbortController();
    abortRef.current = controller;
    useStore.getState().setStreaming(true);
    try {
      await streamChat(
        {
          model: settings.model,
          messages,
          system: settings.system,
          temperature: settings.temperature,
          maxTokens: settings.maxTokens,
          tools: settings.tools,
          webSearch: settings.webSearch,
        },
        settings.token,
        (event) => useStore.getState().applyEvent(conversationId, assistantId, event),
        controller.signal,
      );
    } catch (error) {
      if ((error as Error).name !== 'AbortError') {
        useStore.getState().failMessage(conversationId, assistantId, (error as Error).message);
      }
    } finally {
      useStore.getState().setStreaming(false);
      abortRef.current = null;
    }
  }, []);

  const stop = useCallback(() => abortRef.current?.abort(), []);

  return { send, stop };
}
