import { useEffect, useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { ChatView } from './components/ChatView';
import { ArtifactPanel } from './components/ArtifactPanel';
import { SettingsModal } from './components/SettingsModal';
import { TokenGate } from './components/TokenGate';
import { useStore } from './store';

export default function App() {
  const token = useStore((state) => state.settings.token);
  const theme = useStore((state) => state.settings.theme);
  const dir = useStore((state) => state.settings.dir);
  const [settingsOpen, setSettingsOpen] = useState(false);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
  }, [theme]);

  useEffect(() => {
    document.documentElement.dir = dir;
  }, [dir]);

  if (!token) {
    return <TokenGate />;
  }

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar onOpenSettings={() => setSettingsOpen(true)} />
      <ChatView />
      <ArtifactPanel />
      {settingsOpen && <SettingsModal onClose={() => setSettingsOpen(false)} />}
    </div>
  );
}
