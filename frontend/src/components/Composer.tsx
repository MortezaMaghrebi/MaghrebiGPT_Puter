import { useRef, useState } from 'react';
import { Loader2, Paperclip, Send, Square } from 'lucide-react';
import { uploadFiles } from '../api';
import { useSend } from '../hooks/useSend';
import { useStore } from '../store';
import { AttachmentChip } from './AttachmentChip';
import type { Attachment } from '../types';

export function Composer() {
  const token = useStore((state) => state.settings.token);
  const model = useStore((state) => state.settings.model);
  const streaming = useStore((state) => state.streaming);
  const { send, stop } = useSend();

  const [text, setText] = useState('');
  const [pending, setPending] = useState<Attachment[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  async function addFiles(files: FileList | File[]) {
    const list = Array.from(files);
    if (list.length === 0) return;
    setUploading(true);
    setError(null);
    try {
      const uploaded = await uploadFiles(list, token);
      setPending((current) => [...current, ...uploaded]);
    } catch (uploadError) {
      setError((uploadError as Error).message);
    } finally {
      setUploading(false);
    }
  }

  async function submit() {
    const content = text.trim();
    if (streaming || !model) return;
    if (!content && pending.length === 0) return;
    const attachments = pending;
    setText('');
    setPending([]);
    setError(null);
    await send(content, attachments);
  }

  return (
    <div
      className={`border-t border-slate-200 p-3 dark:border-slate-800 ${
        dragging ? 'bg-indigo-50 dark:bg-indigo-950/30' : ''
      }`}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        void addFiles(event.dataTransfer.files);
      }}
    >
      <div className="mx-auto max-w-4xl">
        {pending.length > 0 && (
          <div className="mb-2 flex flex-wrap gap-2">
            {pending.map((attachment) => (
              <AttachmentChip
                key={attachment.id}
                attachment={attachment}
                onRemove={() =>
                  setPending((current) => current.filter((item) => item.id !== attachment.id))
                }
              />
            ))}
          </div>
        )}

        {error && (
          <p className="mb-2 text-xs text-red-500" dir="auto">
            {error}
          </p>
        )}
        {!model && (
          <p className="mb-2 text-xs text-amber-600 dark:text-amber-400">
            ابتدا یک مدل از نوار بالا انتخاب کنید.
          </p>
        )}

        <div className="flex items-end gap-2 rounded-2xl border border-slate-300 bg-white p-2 dark:border-slate-700 dark:bg-slate-900">
          <button
            type="button"
            onClick={() => fileInput.current?.click()}
            disabled={uploading}
            className="rounded-lg p-2 hover:bg-slate-100 disabled:opacity-50 dark:hover:bg-slate-800"
            title="افزودن فایل"
          >
            {uploading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Paperclip className="h-4 w-4" />
            )}
          </button>
          <input
            ref={fileInput}
            type="file"
            multiple
            hidden
            onChange={(event) => {
              void addFiles(event.target.files ?? []);
              event.target.value = '';
            }}
          />

          <textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            onPaste={(event) => {
              if (event.clipboardData.files.length > 0) {
                event.preventDefault();
                void addFiles(event.clipboardData.files);
              }
            }}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                void submit();
              }
            }}
            rows={1}
            dir="auto"
            placeholder="پیام خود را بنویسید یا فایل STL پیوست کنید…"
            className="max-h-48 min-h-[2.25rem] flex-1 resize-none bg-transparent py-2 text-sm outline-none"
          />

          {streaming ? (
            <button
              type="button"
              onClick={stop}
              className="rounded-lg bg-red-600 p-2 text-white hover:bg-red-500"
              title="توقف"
            >
              <Square className="h-4 w-4" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => void submit()}
              disabled={!model || (!text.trim() && pending.length === 0)}
              className="rounded-lg bg-indigo-600 p-2 text-white hover:bg-indigo-500 disabled:opacity-40"
              title="ارسال"
            >
              <Send className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
