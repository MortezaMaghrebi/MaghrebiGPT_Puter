import { useMemo, useState } from 'react';
import { ChevronDown, Loader2, RefreshCw, Search } from 'lucide-react';
import { useModels } from '../hooks/useModels';
import { useStore } from '../store';

export function ModelPicker() {
  const models = useStore((state) => state.models);
  const loading = useStore((state) => state.modelsLoading);
  const error = useStore((state) => state.modelsError);
  const model = useStore((state) => state.settings.model);
  const updateSettings = useStore((state) => state.updateSettings);
  const { refresh } = useModels();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [custom, setCustom] = useState('');

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return models;
    return models.filter((item) => {
      const id = String(item.id ?? '').toLowerCase();
      const name = String(item.name ?? '').toLowerCase();
      const provider = String(item.provider ?? '').toLowerCase();
      return id.includes(needle) || name.includes(needle) || provider.includes(needle);
    });
  }, [models, query]);

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
      >
        {loading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
        <span className="max-w-56 truncate" dir="ltr">
          {model || 'انتخاب مدل'}
        </span>
        <ChevronDown className="h-3.5 w-3.5" />
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-10" onClick={() => setOpen(false)} />
          <div className="absolute z-20 mt-1 w-80 rounded-xl border border-slate-200 bg-white p-2 shadow-xl dark:border-slate-700 dark:bg-slate-900">
            <div className="flex items-center gap-2 rounded-lg border border-slate-200 px-2 dark:border-slate-700">
              <Search className="h-3.5 w-3.5 text-slate-400" />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="جستجوی مدل…"
                className="w-full bg-transparent py-1.5 text-sm outline-none"
                autoFocus
              />
              <button
                type="button"
                onClick={refresh}
                className="rounded p-1 hover:bg-slate-100 dark:hover:bg-slate-800"
                title="تازه‌سازی فهرست مدل‌ها"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              </button>
            </div>

            {error && (
              <p className="mt-2 px-1 text-xs text-red-500" dir="auto">
                {error}
              </p>
            )}

            <div className="mt-2 max-h-72 overflow-y-auto">
              {filtered.length === 0 && !loading && (
                <p className="px-2 py-4 text-center text-xs text-slate-400">
                  مدلی یافت نشد.
                </p>
              )}
              {filtered.map((item) => {
                const id = String(item.id);
                return (
                  <button
                    key={id}
                    type="button"
                    onClick={() => {
                      updateSettings({ model: id });
                      setOpen(false);
                    }}
                    className={`flex w-full flex-col rounded-lg px-2 py-1.5 text-start text-xs hover:bg-slate-100 dark:hover:bg-slate-800 ${
                      id === model ? 'bg-slate-100 dark:bg-slate-800' : ''
                    }`}
                  >
                    <span className="truncate font-medium" dir="ltr">
                      {id}
                    </span>
                    <span className="truncate text-slate-400" dir="ltr">
                      {String(item.name ?? '')}
                      {item.provider ? ` · ${item.provider}` : ''}
                    </span>
                  </button>
                );
              })}
            </div>

            <div className="mt-2 flex gap-1 border-t border-slate-200 pt-2 dark:border-slate-700">
              <input
                value={custom}
                onChange={(event) => setCustom(event.target.value)}
                placeholder="شناسه دلخواه مدل"
                dir="ltr"
                className="w-full rounded-lg border border-slate-200 bg-transparent px-2 py-1 text-xs outline-none dark:border-slate-700"
              />
              <button
                type="button"
                onClick={() => {
                  if (!custom.trim()) return;
                  updateSettings({ model: custom.trim() });
                  setCustom('');
                  setOpen(false);
                }}
                className="shrink-0 rounded-lg bg-indigo-600 px-2 py-1 text-xs text-white hover:bg-indigo-500"
              >
                ثبت
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
