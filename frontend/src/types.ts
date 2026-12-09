export type AttachmentPreview = {
  type: 'image' | 'audio' | 'video' | 'text' | 'table' | 'stl';
  url?: string;
  text?: string;
  sheet?: string;
  columns?: string[];
  rows?: string[][];
  totalRows?: number;
};

export type Attachment = {
  id: string;
  name: string;
  size: number;
  mime: string;
  kind: string;
  preview?: AttachmentPreview | null;
  warning?: string | null;
  transcript?: string | null;
};

export type Asset = {
  id: string;
  name: string;
  size: number;
  mime: string;
  kind: 'image' | 'audio' | 'file';
  url: string;
};

export type ToolPart = {
  type: 'tool';
  id: string;
  name: string;
  args: unknown;
  status: 'running' | 'done' | 'error';
  summary?: string;
};

export type Part =
  | { type: 'text'; text: string }
  | { type: 'reasoning'; text: string }
  | ToolPart
  | { type: 'asset'; asset: Asset }
  | { type: 'warning'; message: string };

export type Usage = {
  inputTokens?: number;
  outputTokens?: number;
  reasoningTokens?: number;
  cacheReadTokens?: number;
  cost?: number;
};

export type Message = {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  attachments?: Attachment[];
  parts?: Part[];
  createdAt: number;
  model?: string;
  usage?: Usage;
  error?: string;
};

export type Conversation = {
  id: string;
  title: string;
  messages: Message[];
  createdAt: number;
  updatedAt: number;
};

export type Settings = {
  token: string;
  model: string;
  system: string;
  temperature: number;
  maxTokens: number;
  tools: string[];
  webSearch: boolean;
  theme: 'dark' | 'light';
  dir: 'rtl' | 'ltr';
};

export type Artifact = {
  title: string;
  language: string;
  code: string;
};

export type ModelInfo = {
  id: string;
  name?: string;
  provider?: string;
  [key: string]: unknown;
};

export type ChatEvent =
  | { type: 'start'; model: string }
  | { type: 'text'; text: string }
  | { type: 'reasoning'; text: string }
  | { type: 'tool_call'; id: string; name: string; args: unknown }
  | { type: 'tool_result'; id: string; name: string; ok: boolean; summary: string }
  | { type: 'asset'; asset: Asset }
  | { type: 'warning'; message: string }
  | { type: 'usage'; usage?: unknown; usageDetails?: Record<string, number>; finishReason?: string }
  | { type: 'usage_total'; usage: Usage }
  | { type: 'error'; message: string; code?: string }
  | { type: 'done' };
