import { useState } from 'react';
import { Eye, EyeOff, KeyRound } from 'lucide-react';
import { useStore } from '../store';

export function TokenGate() {
  const updateSettings = useStore((state) => state.updateSettings);
  const [value, setValue] = useState('');
  const [show, setShow] = useState(false);

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4 dark:bg-slate-950">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2">
          <KeyRound className="h-5 w-5 text-indigo-500" />
          <h1 className="text-lg font-bold">MaghrebiGPT</h1>
        </div>
        <p className="mt-2 text-sm leading-relaxed text-slate-500">
          برای استفاده از برنامه، توکن حساب Puter خود را وارد کنید. توکن فقط در مرورگر شما
          (localStorage) ذخیره می‌شود و به هیچ جای دیگری ارسال نمی‌شود.
        </p>

        <div className="mt-4 flex items-center gap-2 rounded-xl border border-slate-300 px-3 dark:border-slate-700">
          <input
            value={value}
            onChange={(event) => setValue(event.target.value)}
            type={show ? 'text' : 'password'}
            dir="ltr"
            placeholder="puter token"
            className="w-full bg-transparent py-2.5 text-sm outline-none"
            onKeyDown={(event) => {
              if (event.key === 'Enter' && value.trim()) {
                updateSettings({ token: value.trim() });
              }
            }}
          />
          <button
            type="button"
            onClick={() => setShow((current) => !current)}
            className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>

        <button
          type="button"
          disabled={!value.trim()}
          onClick={() => updateSettings({ token: value.trim() })}
          className="mt-4 w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-40"
        >
          ورود
        </button>
      </div>
    </div>
  );
}
