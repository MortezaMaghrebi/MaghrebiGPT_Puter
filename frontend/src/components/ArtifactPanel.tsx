import { useEffect, useMemo, useState } from 'react';
import hljs from 'highlight.js';
import { Check, Copy, Download, X } from 'lucide-react';
import { useStore } from '../store';

const EXTENSIONS: Record<string, string> = {
  html: 'html',
  htm: 'html',
  python: 'py',
  py: 'py',
  javascript: 'js',
  js: 'js',
  typescript: 'ts',
  ts: 'ts',
  json: 'json',
  css: 'css',
  sql: 'sql',
  markdown: 'md',
  md: 'md',
  text: 'txt',
};

export function ArtifactPanel() {
  const artifact = useStore((state) => state.artifact);
  const setArtifact = useStore((state) => state.setArtifact);
  const [tab, setTab] = useState<'preview' | 'code'>('code');
  const [copied, setCopied] = useState(false);

  const canPreview = artifact?.language === 'html' || artifact?.language === 'htm';

  useEffect(() => {
    setTab(canPreview ? 'preview' : 'code');
  }, [artifact, canPreview]);

  const highlighted = useMemo(() => {
    if (!artifact) return '';
    try {
      if (hljs.getLanguage(artifact.language)) {
        return hljs.highlight(artifact.code, { language: artifact.language }).value;
      }
      return hljs.highlightAuto(artifact.code).value;
    } catch {
      return artifact.code
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
    }
  }, [artifact]);

  if (!artifact) return null;

  const isEmpty = artifact.code.trim().length === 0;

  return (
    <section className="flex w-[42rem] max-w-[50vw] shrink-0 flex-col border-s border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <header className="flex items-center justify-between gap-2 border-b border-slate-200 px-3 py-2 dark:border-slate-800">
        <div className="flex min-w-0 items-center gap-2">
          <span className="truncate text-sm font-medium">{artifact.title}</span>
          {canPreview && (
            <div className="flex rounded-lg bg-slate-100 p-0.5 text-xs dark:bg-slate-800">
              <button
                type="button"
                onClick={() => setTab('preview')}
                className={`rounded-md px-2 py-1 ${
                  tab === 'preview' ? 'bg-white shadow-sm dark:bg-slate-700' : ''
                }`}
              >
                پیش‌نمایش
              </button>
              <button
                type="button"
                onClick={() => setTab('code')}
                className={`rounded-md px-2 py-1 ${
                  tab === 'code' ? 'bg-white shadow-sm dark:bg-slate-700' : ''
                }`}
              >
                کد
              </button>
            </div>
          )}
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => {
              navigator.clipboard.writeText(artifact.code);
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            }}
            className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
            title="کپی"
          >
            {copied ? <Check className="h-4 w-4 text-emerald-500" /> : <Copy className="h-4 w-4" />}
          </button>
          <button
            type="button"
            onClick={() => {
              const url = URL.createObjectURL(
                new Blob([artifact.code], { type: 'text/plain;charset=utf-8' }),
              );
              const anchor = document.createElement('a');
              anchor.href = url;
              anchor.download = `artifact.${EXTENSIONS[artifact.language] ?? 'txt'}`;
              anchor.click();
              URL.revokeObjectURL(url);
            }}
            className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
            title="دانلود"
          >
            <Download className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setArtifact(null)}
            className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
            title="بستن"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </header>

      <div className="min-h-0 flex-1">
        {isEmpty ? (
          <p className="p-6 text-center text-sm text-slate-400">
            روی «پیش‌نمایش» یا «نمایش در پنل کناری» در یکی از بلوک‌های کد کلیک کنید.
          </p>
        ) : tab === 'preview' && canPreview ? (
          <iframe
            title="preview"
            sandbox="allow-scripts"
            referrerPolicy="no-referrer"
            srcDoc={artifact.code}
            className="h-full w-full bg-white"
          />
        ) : (
          <pre className="h-full overflow-auto p-4 text-sm" dir="ltr">
            <code className="hljs" dangerouslySetInnerHTML={{ __html: highlighted }} />
          </pre>
        )}
      </div>
    </section>
  );
}
