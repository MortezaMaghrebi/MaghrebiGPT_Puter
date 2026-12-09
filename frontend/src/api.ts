import type { Asset, Attachment, ChatEvent, ModelInfo } from './types';

export type ChatPayload = {
  model: string;
  messages: { role: 'user' | 'assistant' | 'system'; content: string; attachments?: string[] }[];
  system?: string;
  temperature?: number;
  maxTokens?: number;
  tools?: string[];
  webSearch?: boolean;
};

function authHeaders(token?: string): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function readError(response: Response): Promise<string> {
  try {
    const data = await response.json();
    const detail = data?.detail ?? data;
    if (typeof detail === 'string') return detail;
    if (detail?.message) return detail.message;
    return JSON.stringify(detail);
  } catch {
    return `خطای HTTP ${response.status}`;
  }
}

export async function fetchModels(token: string): Promise<ModelInfo[]> {
  const response = await fetch('/api/models', { headers: authHeaders(token) });
  if (!response.ok) throw new Error(await readError(response));
  const data = await response.json();
  return Array.isArray(data.models) ? data.models : [];
}

export async function uploadFiles(files: File[], token?: string): Promise<Attachment[]> {
  const form = new FormData();
  files.forEach((file) => form.append('files', file));
  const response = await fetch('/api/files', {
    method: 'POST',
    headers: authHeaders(token),
    body: form,
  });
  if (!response.ok) throw new Error(await readError(response));
  const data = await response.json();
  return data.attachments ?? [];
}

export async function fetchAttachment(id: string): Promise<Attachment> {
  const response = await fetch(`/api/files/${id}`);
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
}

export async function textToSpeech(text: string, token: string): Promise<Asset> {
  const response = await fetch('/api/ai/tts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders(token) },
    body: JSON.stringify({ text: text.slice(0, 3000) }),
  });
  if (!response.ok) throw new Error(await readError(response));
  const data = await response.json();
  return data.asset;
}

export async function streamChat(
  payload: ChatPayload,
  token: string,
  onEvent: (event: ChatEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders(token) },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok || !response.body) throw new Error(await readError(response));

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  const flush = (block: string) => {
    for (const line of block.split('\n')) {
      if (!line.startsWith('data:')) continue;
      const raw = line.slice(5).trim();
      if (!raw) continue;
      try {
        onEvent(JSON.parse(raw) as ChatEvent);
      } catch {
        // Ignore malformed frames; the stream stays usable.
      }
    }
  };

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const blocks = buffer.split('\n\n');
    buffer = blocks.pop() ?? '';
    blocks.forEach(flush);
  }
  if (buffer.trim()) flush(buffer);
}
