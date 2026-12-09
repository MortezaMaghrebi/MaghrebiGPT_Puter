import { useState } from 'react';
import {
  AlertTriangle,
  Check,
  Copy,
  Loader2,
  Sparkles,
  Volume2,
} from 'lucide-react';
import { Markdown } from './Markdown';
import { AssetCard } from './AssetCard';
import { AttachmentPreview } from './AttachmentChip';
import { textToSpeech } from '../api';
import { messageText, useStore } from '../store';
import type { Message, Part, ToolPart } from '../types';

const TOOL_LABELS: Record<string, string> = {
  create_stl: 'ساخت STL',
  create_file: 'ساخت فایل',
  create_zip: 'ساخت فایل فشرده',
  generate_image: 'تولید تصویر',
  text_to_speech: 'تبدیل متن به گفتار',
};

function ToolBlock({ part }: { part: ToolPart }) {
  return (
    <div className="my-2 flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-800 dark:bg-slate-900">
      {part.status === 'running' && <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-500" />}
      {part.status === 'done' && <Check className="h-3.5 w-3.5 text-emerald-500" />}
      {part.status === 'error' && <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />}
      <span className="font-medium">{TOOL_LABELS[part.name] ?? part.name}</span>
      {part.summary && <span className="truncate text-slate-400">{part.summary}</span>}
    </div>
  );
}

function PartView({ part }: { part: Part }) {
  switch (part.type) {
    case 'text':
      return <Markdown text={part.text} />;
    case 'reasoning':
      return (
        <details className="my-2 rounded-lg bg-slate-100 px-3 py-2 text-xs dark:bg-slate-900">
          <summary className="cursor-pointer text-slate-500">استدلال مدل</summary>
          <div dir="auto" className="mt-2 whitespace-pre-wrap leading-relaxed">
            {part.text}
          </div>
        </details>
      );
    case 'tool':
      return <ToolBlock part={part} />;
    case 'asset':
      return <AssetCard asset={part.asset} />;
    case 'warning':
      return (
        <p className="my-2 flex items-center gap-1 text-xs text-amber-600 dark:text-amber-400">
          <AlertTriangle className="h-3.5 w-3.5" />
          {part.message}
        </p>
      );
    default:
      return null;
  }
}

export function MessageItem({
  message,
  conversationId,
}: {
  message: Message;
  conversationId: string;
}) {
  const token = useStore((state) => state.settings.token);
  const addAsset = useStore((state) => state.addAsset);
  const [copied, setCopied] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [speechError, setSpeechError] = useState<string | null>(null);

  if (message.role === 'user') {
    return (
      <div className="flex flex-col items-end gap-2">
        {message.attachments && message.attachments.length > 0 && (
          <div className="flex flex-col items-end gap-2">
            {message.attachments.map((attachment) => (
              <AttachmentPreview key={attachment.id} attachment={attachment} />
            ))}
          </div>
        )}
        {message.content && (
          <div
            dir="auto"
            className="max-w-3xl whitespace-pre-wrap rounded-2xl bg-indigo-600 px-4 py-2.5 text-white"
          >
            {message.content}
          </div>
        )}
      </div>
    );
  }

  const text = messageText(message);
  const parts = message.parts ?? [];

  async function speak() {
    if (!text.trim() || speaking) return;
    setSpeaking(true);
    setSpeechError(null);
    try {
      const asset = await textToSpeech(text, token);
      addAsset(conversationId, message.id, asset);
    } catch (error) {
      setSpeechError((error as Error).message);
    } finally {
      setSpeaking(false);
    }
  }

  return (
    <div className="flex gap-3">
      <div className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-white">
        <Sparkles className="h-4 w-4" />
      </div>
      <div className="min-w-0 flex-1">
        {parts.map((part, index) => (
          <PartView key={index} part={part} />
        ))}
        {parts.length === 0 && !message.error && (
          <Loader2 className="h-4 w-4 animate-spin text-slate-400" />
        )}
        {message.error && (
          <div className="my-2 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-600 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-400">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span dir="auto">{message.error}</span>
          </div>
        )}
        {speechError && (
          <p className="mt-1 text-xs text-red-500" dir="auto">
            {speechError}
          </p>
        )}

        <div className="mt-2 flex items-center gap-2 text-xs text-slate-400">
          {text && (
            <>
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard.writeText(text);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1500);
                }}
                className="flex items-center gap-1 rounded px-1.5 py-1 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5" />}
                کپی
              </button>
              <button
                type="button"
                onClick={speak}
                disabled={speaking}
                className="flex items-center gap-1 rounded px-1.5 py-1 hover:bg-slate-100 disabled:opacity-50 dark:hover:bg-slate-800"
              >
                {speaking ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Volume2 className="h-3.5 w-3.5" />
                )}
                خواندن
              </button>
            </>
          )}
          {message.usage && (
            <span dir="ltr">
              {message.usage.inputTokens ?? 0} in · {message.usage.outputTokens ?? 0} out
              {typeof message.usage.cost === 'number' && message.usage.cost > 0
                ? ` · $${(message.usage.cost / 1e8).toFixed(6)}`
                : ''}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
