import { useEffect, useRef, useState } from 'react';
import { PanelRight, Wrench } from 'lucide-react';
import { Composer } from './Composer';
import { MessageItem } from './MessageItem';
import { ModelPicker } from './ModelPicker';
import { useSend } from '../hooks/useSend';
import { useStore } from '../store';

const TOOL_OPTIONS = [
  { id: 'create_file', label: 'ساخت فایل (Word، Excel، کد…)' },
  { id: 'create_stl', label: 'ساخت مدل STL' },
  { id: 'create_zip', label: 'ساخت فایل فشرده' },
  { id: 'generate_image', label: 'تولید تصویر' },
  { id: 'text_to_speech', label: 'تبدیل متن به گفتار' },
];

const SUGGESTIONS = [
  'یک گزارش Word کوتاه درباره وضعیت پروژه بنویس و فایلش را بساز',
  'یک تصویر از شهر تهران در شب با نورهای نئونی تولید کن',
  'یک جدول اکسل از برنامه هفتگی من بساز',
  'متن «سلام، به MaghrebiGPT خوش آمدید» را به گفتار تبدیل کن',
];

function ToolsMenu() {
  const tools = useStore((state) => state.settings.tools);
  const webSearch = useStore((state) => state.settings.webSearch);
  const updateSettings = useStore((state) => state.updateSettings);
  const [open, setOpen] = useState(false);

  const activeCount = tools.length + (webSearch ? 1 : 0);

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
      >
        <Wrench className="h-3.5 w-3.5" />
        ابزارها
        {activeCount > 0 && (
          <span className="rounded-full bg-indigo-600 px-1.5 text-xs text-white">
            {activeCount}
          </span>
        )}
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-10" onClick={() => setOpen(false)} />
          <div className="absolute z-20 mt-1 w-64 rounded-xl border border-slate-200 bg-white p-2 shadow-xl dark:border-slate-700 dark:bg-slate-900">
            {TOOL_OPTIONS.map((option) => (
              <label
                key={option.id}
                className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-xs hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <input
                  type="checkbox"
                  checked={tools.includes(option.id)}
                  onChange={(event) =>
                    updateSettings({
                      tools: event.target.checked
                        ? [...tools, option.id]
                        : tools.filter((item) => item !== option.id),
                    })
                  }
                />
                {option.label}
              </label>
            ))}
            <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-xs hover:bg-slate-100 dark:hover:bg-slate-800">
              <input
                type="checkbox"
                checked={webSearch}
                onChange={(event) => updateSettings({ webSearch: event.target.checked })}
              />
              جستجوی وب (مدل‌های پشتیبان)
            </label>
          </div>
        </>
      )}
    </div>
  );
}

export function ChatView() {
  const conversations = useStore((state) => state.conversations);
  const activeId = useStore((state) => state.activeId);
  const artifact = useStore((state) => state.artifact);
  const setArtifact = useStore((state) => state.setArtifact);
  const { send } = useSend();
  const bottom = useRef<HTMLDivElement>(null);

  const conversation = conversations.find((item) => item.id === activeId);
  const messages = conversation?.messages ?? [];

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length, activeId]);

  return (
    <main className="flex min-w-0 flex-1 flex-col">
      <header className="flex items-center justify-between gap-2 border-b border-slate-200 px-4 py-2.5 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <ModelPicker />
          <ToolsMenu />
        </div>
        <button
          type="button"
          onClick={() => setArtifact(artifact ? null : { title: 'پنل پیش‌نمایش', language: 'text', code: '' })}
          className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800"
          title="پنل پیش‌نمایش"
        >
          <PanelRight className="h-4 w-4" />
        </button>
      </header>

      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="mx-auto max-w-4xl space-y-6">
          {messages.length === 0 ? (
            <div className="py-16 text-center">
              <h1 className="text-2xl font-bold">MaghrebiGPT</h1>
              <p className="mt-2 text-sm text-slate-500">
                فایل بفرستید، سؤال بپرسید، و خروجی‌ها را به صورت فایل، تصویر و صدا دریافت کنید.
              </p>
              <div className="mx-auto mt-8 grid max-w-2xl gap-2 sm:grid-cols-2">
                {SUGGESTIONS.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    onClick={() => void send(suggestion, [])}
                    className="rounded-xl border border-slate-200 px-3 py-3 text-start text-xs leading-relaxed hover:border-indigo-400 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-900"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <MessageItem
                key={message.id}
                message={message}
                conversationId={conversation!.id}
              />
            ))
          )}
          <div ref={bottom} />
        </div>
      </div>

      <Composer />
    </main>
  );
}
