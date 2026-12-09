import { isValidElement, useState, type ReactNode } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import { Check, Copy, Download, Eye, PanelRight } from 'lucide-react';
import { useStore } from '../store';

const EXTENSIONS: Record<string, string> = {
  python: 'py',
  py: 'py',
  javascript: 'js',
  js: 'js',
  typescript: 'ts',
  ts: 'ts',
  tsx: 'tsx',
  jsx: 'jsx',
  json: 'json',
  html: 'html',
  htm: 'html',
  css: 'css',
  sql: 'sql',
  bash: 'sh',
  sh: 'sh',
  yaml: 'yaml',
  yml: 'yml',
  xml: 'xml',
  markdown: 'md',
  md: 'md',
  csv: 'csv',
  text: 'txt',
};

function extractText(node: ReactNode): string {
  if (node === null || node === undefined || typeof node === 'boolean') return '';
  if (typeof node === 'string' || typeof node === 'number') return String(node);
  if (Array.isArray(node)) return node.map(extractText).join('');
  if (isValidElement(node)) {
    return extractText((node.props as { children?: ReactNode }).children);
  }
  return '';
}

function downloadText(name: string, content: string) {
  const url = URL.createObjectURL(new Blob([content], { type: 'text/plain;charset=utf-8' }));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  URL.revokeObjectURL(url);
}

type CodeProps = {
  className?: string;
  children?: ReactNode;
};

function Code({ className = '', children }: CodeProps) {
  const language = /language-([\w-]+)/.exec(className)?.[1];
  const raw = extractText(children).replace(/\n$/, '');
  const isBlock = Boolean(language) || raw.includes('\n') || className.includes('hljs');
  const setArtifact = useStore((state) => state.setArtifact);
  const [copied, setCopied] = useState(false);

  if (!isBlock) {
    return <code className={className}>{children}</code>;
  }

  const label = language || 'text';
  const isHtml = label === 'html' || label === 'htm';
  const artifact = { title: `قطعه کد (${label})`, language: label, code: raw };

  return (
    <div
      className="my-3 overflow-hidden rounded-lg border border-slate-200 dark:border-slate-800"
      dir="ltr"
    >
      <div className="flex items-center justify-between gap-2 bg-slate-100 px-3 py-1.5 text-xs dark:bg-slate-900">
        <span className="font-mono text-slate-500">{label}</span>
        <div className="flex items-center gap-1">
          {isHtml && (
            <button
              type="button"
              onClick={() => setArtifact(artifact)}
              className="flex items-center gap-1 rounded px-1.5 py-1 hover:bg-slate-200 dark:hover:bg-slate-800"
            >
              <Eye className="h-3.5 w-3.5" />
              پیش‌نمایش
            </button>
          )}
          <button
            type="button"
            onClick={() => setArtifact(artifact)}
            className="rounded p-1 hover:bg-slate-200 dark:hover:bg-slate-800"
            title="نمایش در پنل کناری"
          >
            <PanelRight className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => {
              navigator.clipboard.writeText(raw);
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            }}
            className="rounded p-1 hover:bg-slate-200 dark:hover:bg-slate-800"
            title="کپی"
          >
            {copied ? <Check className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5" />}
          </button>
          <button
            type="button"
            onClick={() => downloadText(`snippet.${EXTENSIONS[label] ?? 'txt'}`, raw)}
            className="rounded p-1 hover:bg-slate-200 dark:hover:bg-slate-800"
            title="دانلود"
          >
            <Download className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
      <pre className="overflow-x-auto p-3 text-sm">
        <code className={className}>{children}</code>
      </pre>
    </div>
  );
}

export function Markdown({ text }: { text: string }) {
  return (
    <div className="md" dir="auto">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeHighlight]}
        components={{
          code: Code,
          pre: ({ children }) => <>{children}</>,
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noreferrer noopener">
              {children}
            </a>
          ),
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
