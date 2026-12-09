import { useState } from 'react';
import { Eye, EyeOff, X } from 'lucide-react';
import { useStore } from '../store';

const TOOL_OPTIONS = [
  { id: 'create_file', label: 'ساخت فایل (Word، Excel، کد…)' },
  { id: 'create_stl', label: 'ساخت مدل STL' },
  { id: 'create_zip', label: 'ساخت فایل فشرده' },
  { id: 'generate_image', label: 'تولید تصویر' },
  { id: 'text_to_speech', label: 'تبدیل متن به گفتار' },
];

export function SettingsModal({ onClose }: { onClose: () => void }) {
  const settings = useStore((state) => state.settings);
  const updateSettings = useStore((state) => state.updateSettings);
  const [showToken, setShowToken] = useState(false);

  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center bg-black/40 p-4">
      <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-slate-200 bg-white p-5 shadow-xl dark:border-slate-700 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold">تنظیمات</h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4 text-sm">
          <div>
            <label className="mb-1 block text-xs text-slate-500">توکن Puter</label>
            <div className="flex items-center gap-2 rounded-xl border border-slate-300 px-3 dark:border-slate-700">
              <input
                value={settings.token}
                onChange={(event) => updateSettings({ token: event.target.value })}
                type={showToken ? 'text' : 'password'}
                dir="ltr"
                className="w-full bg-transparent py-2 text-sm outline-none"
              />
              <button
                type="button"
                onClick={() => setShowToken((current) => !current)}
                className="rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                {showToken ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
            <button
              type="button"
              onClick={() => {
                updateSettings({ token: '' });
                onClose();
              }}
              className="mt-2 text-xs text-red-500 hover:underline"
            >
              حذف توکن و خروج
            </button>
          </div>

          <div>
            <label className="mb-1 block text-xs text-slate-500">پیام سیستمی (اختیاری)</label>
            <textarea
              value={settings.system}
              onChange={(event) => updateSettings({ system: event.target.value })}
              rows={4}
              dir="auto"
              placeholder="مثلاً: همیشه پاسخ‌ها را به فارسی و خلاصه بنویس."
              className="w-full rounded-xl border border-slate-300 bg-transparent p-2.5 text-sm outline-none dark:border-slate-700"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs text-slate-500">
                دما ({settings.temperature.toFixed(1)})
              </label>
              <input
                type="range"
                min={0}
                max={2}
                step={0.1}
                value={settings.temperature}
                onChange={(event) => updateSettings({ temperature: Number(event.target.value) })}
                className="w-full"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-500">حداکثر توکن خروجی</label>
              <input
                type="number"
                min={1}
                max={262144}
                value={settings.maxTokens}
                onChange={(event) => updateSettings({ maxTokens: Number(event.target.value) })}
                dir="ltr"
                className="w-full rounded-xl border border-slate-300 bg-transparent px-2.5 py-2 text-sm outline-none dark:border-slate-700"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs text-slate-500">ابزارهای فعال</label>
            <div className="space-y-1">
              {TOOL_OPTIONS.map((option) => (
                <label key={option.id} className="flex items-center gap-2 text-xs">
                  <input
                    type="checkbox"
                    checked={settings.tools.includes(option.id)}
                    onChange={(event) =>
                      updateSettings({
                        tools: event.target.checked
                          ? [...settings.tools, option.id]
                          : settings.tools.filter((item) => item !== option.id),
                      })
                    }
                  />
                  {option.label}
                </label>
              ))}
              <label className="flex items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={settings.webSearch}
                  onChange={(event) => updateSettings({ webSearch: event.target.checked })}
                />
                جستجوی وب
              </label>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs text-slate-500">پوسته</label>
              <select
                value={settings.theme}
                onChange={(event) =>
                  updateSettings({ theme: event.target.value as 'dark' | 'light' })
                }
                className="w-full rounded-xl border border-slate-300 bg-transparent px-2.5 py-2 text-sm outline-none dark:border-slate-700"
              >
                <option value="dark">تیره</option>
                <option value="light">روشن</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-500">جهت صفحه</label>
              <select
                value={settings.dir}
                onChange={(event) => updateSettings({ dir: event.target.value as 'rtl' | 'ltr' })}
                className="w-full rounded-xl border border-slate-300 bg-transparent px-2.5 py-2 text-sm outline-none dark:border-slate-700"
              >
                <option value="rtl">راست‌به‌چپ</option>
                <option value="ltr">چپ‌به‌راست</option>
              </select>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
