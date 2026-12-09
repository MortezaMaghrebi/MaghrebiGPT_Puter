import {
  AlertTriangle,
  FileCode,
  FileText,
  Film,
  Image as ImageIcon,
  Table,
  Volume2,
  X,
} from 'lucide-react';
import { formatSize } from './AssetCard';
import { StlPreview } from './StlPreview';
import type { Attachment } from '../types';

function KindIcon({ kind }: { kind: string }) {
  const className = 'h-4 w-4 shrink-0 text-slate-400';
  switch (kind) {
    case 'image':
      return <ImageIcon className={className} />;
    case 'sheet':
      return <Table className={className} />;
    case 'audio':
      return <Volume2 className={className} />;
    case 'video':
      return <Film className={className} />;
    case 'text':
      return <FileCode className={className} />;
    default:
      return <FileText className={className} />;
  }
}

export function AttachmentChip({
  attachment,
  onRemove,
}: {
  attachment: Attachment;
  onRemove?: () => void;
}) {
  const thumbnail =
    attachment.preview?.type === 'image' || attachment.preview?.type === 'video'
      ? attachment.preview.url
      : undefined;

  return (
    <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900">
      {thumbnail ? (
        <img src={thumbnail} alt="" className="h-8 w-8 rounded object-cover" />
      ) : (
        <KindIcon kind={attachment.kind} />
      )}
      <div className="min-w-0">
        <div className="max-w-40 truncate" title={attachment.name}>
          {attachment.name}
        </div>
        <div className="flex items-center gap-1 text-slate-400">
          {formatSize(attachment.size)}
          {attachment.warning && <AlertTriangle className="h-3 w-3 text-amber-500" />}
        </div>
      </div>
      {onRemove && (
        <button
          type="button"
          onClick={onRemove}
          className="rounded p-0.5 hover:bg-slate-100 dark:hover:bg-slate-800"
          title="حذف پیوست"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  );
}

export function AttachmentPreview({ attachment }: { attachment: Attachment }) {
  const preview = attachment.preview;

  return (
    <div className="max-w-md overflow-hidden rounded-xl border border-slate-200 bg-white text-slate-800 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-100">
      {preview?.type === 'stl' && preview.url && (
        <details>
          <summary className="cursor-pointer p-2 text-xs">پیش‌نمایش STL</summary>
          <StlPreview url={preview.url} />
        </details>
      )}
      {preview?.type === 'image' && preview.url && (
        <img src={preview.url} alt={attachment.name} className="max-h-48 w-full object-contain" />
      )}
      {preview?.type === 'video' && preview.url && (
        <video controls src={preview.url} className="max-h-56 w-full" />
      )}
      {preview?.type === 'audio' && preview.url && (
        <audio controls src={preview.url} className="w-full px-2 pt-2" />
      )}
      {preview?.type === 'table' && preview.columns && (
        <div className="max-h-48 overflow-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-100 dark:bg-slate-800">
              <tr>
                {preview.columns.map((column, index) => (
                  <th key={index} className="border-b border-slate-200 px-2 py-1 text-start dark:border-slate-700">
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(preview.rows ?? []).slice(0, 8).map((row, rowIndex) => (
                <tr key={rowIndex}>
                  {row.map((cell, cellIndex) => (
                    <td key={cellIndex} className="border-b border-slate-100 px-2 py-1 dark:border-slate-800">
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {preview?.type === 'text' && preview.text && (
        <pre
          dir="auto"
          className="max-h-40 overflow-auto whitespace-pre-wrap px-3 py-2 text-xs leading-relaxed"
        >
          {preview.text}
        </pre>
      )}
      {attachment.transcript && (
        <p dir="auto" className="border-t border-slate-100 px-3 py-2 text-xs dark:border-slate-800">
          {attachment.transcript}
        </p>
      )}
      <div className="flex items-center gap-2 border-t border-slate-100 px-3 py-1.5 text-xs dark:border-slate-800">
        <KindIcon kind={attachment.kind} />
        <span className="truncate">{attachment.name}</span>
        <span className="text-slate-400">{formatSize(attachment.size)}</span>
      </div>
      {attachment.warning && (
        <p className="flex items-center gap-1 px-3 pb-2 text-xs text-amber-600 dark:text-amber-400">
          <AlertTriangle className="h-3.5 w-3.5" />
          {attachment.warning}
        </p>
      )}
    </div>
  );
}
