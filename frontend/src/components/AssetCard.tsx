import { useState } from 'react';
import { Download, FileArchive, FileText } from 'lucide-react';
import type { Asset } from '../types';
import { StlPreview } from './StlPreview';

export function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function AssetCard({ asset }: { asset: Asset }) {
  const [preview, setPreview] = useState(false);
  const downloadUrl = `${asset.url}?download=true`;

  return (
    <div className="my-2 max-w-md overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      {asset.kind === 'image' && (
        <img src={asset.url} alt={asset.name} className="max-h-96 w-full object-contain" />
      )}
      {asset.kind === 'audio' && (
        <audio controls src={asset.url} className="w-full px-2 pt-2" />
      )}
      <div className="flex items-center justify-between gap-2 px-3 py-2 text-xs">
        <div className="flex min-w-0 items-center gap-2">
          {asset.kind === 'file' &&
            (asset.name.endsWith('.zip') ? (
              <FileArchive className="h-4 w-4 shrink-0 text-slate-400" />
            ) : (
              <FileText className="h-4 w-4 shrink-0 text-slate-400" />
            ))}
          <span className="truncate" title={asset.name}>
            {asset.name}
          </span>
          <span className="shrink-0 text-slate-400">{formatSize(asset.size)}</span>
        </div>
        {asset.mime === 'model/stl' && (
          <button type="button" aria-expanded={preview} onClick={() => setPreview(!preview)}
            className="shrink-0 rounded-lg bg-slate-100 px-2 py-1 dark:bg-slate-800">
            پیش‌نمایش
          </button>
        )}
        <a
          href={downloadUrl}
          download={asset.name}
          className="flex shrink-0 items-center gap-1 rounded-lg bg-slate-100 px-2 py-1 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700"
        >
          <Download className="h-3.5 w-3.5" />
          دانلود
        </a>
      </div>
      {preview && <StlPreview key={asset.url} url={asset.url} />}
    </div>
  );
}
