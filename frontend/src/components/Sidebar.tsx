import { Moon, Plus, Settings, Sun, Trash2, Languages } from 'lucide-react';
import { useStore } from '../store';

export function Sidebar({ onOpenSettings }: { onOpenSettings: () => void }) {
  const conversations = useStore((state) => state.conversations);
  const activeId = useStore((state) => state.activeId);
  const theme = useStore((state) => state.settings.theme);
  const dir = useStore((state) => state.settings.dir);
  const newConversation = useStore((state) => state.newConversation);
  const selectConversation = useStore((state) => state.selectConversation);
  const deleteConversation = useStore((state) => state.deleteConversation);
  const updateSettings = useStore((state) => state.updateSettings);

  return (
    <aside className="flex w-64 shrink-0 flex-col border-e border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between gap-2 p-3">
        <span className="text-base font-bold tracking-tight">MaghrebiGPT</span>
        <button
          type="button"
          onClick={newConversation}
          className="flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-indigo-500"
        >
          <Plus className="h-3.5 w-3.5" />
          گفتگوی جدید
        </button>
      </div>

      <div className="flex-1 space-y-1 overflow-y-auto px-2 pb-2">
        {conversations.length === 0 && (
          <p className="px-2 py-6 text-center text-xs text-slate-400">هنوز گفتگویی ندارید.</p>
        )}
        {conversations.map((conversation) => (
          <div
            key={conversation.id}
            className={`group flex items-center gap-1 rounded-lg px-2 py-2 text-sm ${
              conversation.id === activeId
                ? 'bg-slate-100 font-medium dark:bg-slate-800'
                : 'hover:bg-slate-50 dark:hover:bg-slate-800/60'
            }`}
          >
            <button
              type="button"
              onClick={() => selectConversation(conversation.id)}
              className="flex-1 truncate text-start"
              title={conversation.title}
            >
              {conversation.title}
            </button>
            <button
              type="button"
              onClick={() => deleteConversation(conversation.id)}
              className="opacity-0 transition group-hover:opacity-100 hover:text-red-500"
              title="حذف گفتگو"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between gap-1 border-t border-slate-200 p-2 dark:border-slate-800">
        <button
          type="button"
          onClick={onOpenSettings}
          className="flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <Settings className="h-4 w-4" />
          تنظیمات
        </button>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => updateSettings({ dir: dir === 'rtl' ? 'ltr' : 'rtl' })}
            className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
            title="تغییر جهت متن"
          >
            <Languages className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => updateSettings({ theme: theme === 'dark' ? 'light' : 'dark' })}
            className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
            title="تغییر پوسته"
          >
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </div>
    </aside>
  );
}
