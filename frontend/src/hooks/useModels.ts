import { useCallback, useEffect } from 'react';
import { fetchModels } from '../api';
import { useStore } from '../store';

export function useModels() {
  const token = useStore((state) => state.settings.token);
  const setModels = useStore((state) => state.setModels);
  const setModelsState = useStore((state) => state.setModelsState);

  const refresh = useCallback(async () => {
    if (!token) return;
    setModelsState(true, null);
    try {
      setModels(await fetchModels(token));
      setModelsState(false, null);
    } catch (error) {
      setModelsState(false, (error as Error).message);
    }
  }, [token, setModels, setModelsState]);

  useEffect(() => {
    if (token && useStore.getState().models.length === 0) {
      void refresh();
    }
  }, [token, refresh]);

  return { refresh };
}
