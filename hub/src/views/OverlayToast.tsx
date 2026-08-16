import {
  CheckmarkCircle24Regular,
  Info24Regular,
  Warning24Regular,
} from '@fluentui/react-icons';
import { listen } from '@tauri-apps/api/event';
import {
  isPermissionGranted,
  requestPermission,
  sendNotification,
} from '@tauri-apps/plugin-notification';
import { useEffect, useState } from 'react';
import { closeOverlay, isTauriRuntime } from '../lib/runtime';
import type { OverlayPayload } from '../types';

async function notifyOverlayResult(payload: OverlayPayload) {
  if (!isTauriRuntime()) return;

  let granted = await isPermissionGranted();
  if (!granted) {
    granted = (await requestPermission()) === 'granted';
  }

  if (!granted) return;

  const body = payload.outputPath
    ? `Output: ${payload.outputPath}`
    : payload.detail ?? payload.filePath;

  sendNotification({
    title: payload.phase === 'success' ? 'Knife finished a task' : 'Knife found an error',
    body,
  });
}

export default function OverlayToast() {
  const [payload, setPayload] = useState<OverlayPayload>({
    phase: 'starting',
    pluginId: 'knife',
    filePath: '',
    progress: 5,
    status: 'Preparing execution...',
    detail: 'Connecting the overlay to the plugin runner.',
    outputPath: null,
  });

  useEffect(() => {
    if (!isTauriRuntime()) return;

    let cancelled = false;
    const unlisten = listen<OverlayPayload>('knife://overlay', (event) => {
      if (!cancelled) {
        setPayload(event.payload);
      }
    });

    return () => {
      cancelled = true;
      unlisten.then((dispose) => dispose());
    };
  }, []);

  useEffect(() => {
    if (payload.phase !== 'success' && payload.phase !== 'error') return;

    notifyOverlayResult(payload).catch(() => {
      // Notification failures should not interrupt the completion overlay.
    });

    const timer = window.setTimeout(() => {
      closeOverlay().catch(() => {
        window.close();
      });
    }, 2400);

    return () => window.clearTimeout(timer);
  }, [payload]);

  const isError = payload.phase === 'error';
  const isDone = payload.phase === 'success';
  const barClass = isError ? 'bg-rose-400' : 'bg-sage-400';
  const progressValue = Math.min(payload.progress, 100);

  return (
    <div className="flex min-h-screen items-end justify-end bg-transparent p-4 text-neutral-100">
      <div className="w-[420px] rounded-2xl border border-knife-lineStrong bg-neutral-950/92 p-4 shadow-2xl backdrop-blur-2xl">
        <div className="flex items-start gap-3">
          <div
            className={`mt-1 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
              isError ? 'bg-rose-500/20 text-rose-200' : 'bg-sage-500/20 text-sage-200'
            }`}
          >
            {isError ? <Warning24Regular aria-hidden="true" className="h-6 w-6" /> : isDone ? <CheckmarkCircle24Regular aria-hidden="true" className="h-6 w-6" /> : <Info24Regular aria-hidden="true" className="h-6 w-6" />}
          </div>

          <div className="min-w-0 flex-1">
            <div className="flex items-center justify-between gap-3">
              <p className="truncate text-sm font-semibold uppercase tracking-[0.2em] text-neutral-400">
                Knife running
              </p>
              <span className="text-sm font-semibold tabular-nums text-neutral-200">{progressValue}%</span>
            </div>

            <h2 className="mt-1 truncate text-lg font-semibold text-neutral-50">{payload.status}</h2>
            <p className="mt-1 line-clamp-2 text-sm text-neutral-300">
              {payload.detail || payload.outputPath || payload.filePath || 'Waiting for plugin output...'}
            </p>

            <div
              className="mt-4 h-2 overflow-hidden rounded-full bg-knife-controlHover"
              role="progressbar"
              aria-label="Plugin execution progress"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progressValue}
            >
              <div
                className={`h-full rounded-full transition-[width,background-color] duration-300 ease-[var(--knife-ease-out)] ${barClass}`}
                style={{ width: `${progressValue}%` }}
              />
            </div>

            <div className="mt-3 flex items-center justify-between text-xs text-neutral-400">
              <span className="truncate">{payload.pluginId}</span>
              <span>{isError ? 'Review details' : isDone ? 'Closing...' : 'Processing...'}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
