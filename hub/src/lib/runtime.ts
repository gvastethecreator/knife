import { invoke } from '@tauri-apps/api/core';

export const overlayWindowLabel = 'overlay';

export const isTauriRuntime = () => {
  return typeof window !== 'undefined' && Boolean((window as any).__TAURI_INTERNALS__?.invoke);
};

export const getWindowLabel = () => {
  if (typeof window === 'undefined') return 'main';
  return (window as any).__TAURI_INTERNALS__?.metadata?.currentWindow?.label ?? 'main';
};

export const closeOverlay = () => {
  if (!isTauriRuntime()) return Promise.resolve();
  return invoke<void>('close_overlay');
};
