import { invoke } from '@tauri-apps/api/core';
import type { HubContext, OperationResult, PluginSummary } from '../types';

const demoPlugins: PluginSummary[] = [
  {
    id: 'com.knife.fibo-rmbg',
    name: 'Remover Fondo (Suite RMBG)',
    version: '0.1.0',
    description: 'Remueve el fondo con modelos RMBG locales y deja un PNG junto al archivo original.',
    environmentType: 'python',
    environmentState: 'missing',
    registered: false,
    contextMenuLabel: 'Knife: Remover Fondo (Suite RMBG)',
    targets: ['image/png', 'image/jpeg', 'image/webp', 'image/bmp', 'image/tiff'],
    path: 'D:\\DEV\\knife\\plugins\\com.knife.fibo-rmbg',
    hasGui: true,
    lastRunAt: null,
    lastOutputPath: null,
    lastError: null,
  },
  {
    id: 'com.knife.echo',
    name: 'Echo Metadata',
    version: '0.1.0',
    description: 'Canary liviano: genera un JSON de metadata para probar Knife sin dependencias pesadas.',
    environmentType: 'python',
    environmentState: 'ready',
    registered: true,
    contextMenuLabel: 'Knife: Echo Metadata',
    targets: ['text/plain', 'image/png', 'image/jpeg'],
    path: 'D:\\DEV\\knife\\plugins\\com.knife.echo',
    hasGui: true,
    lastRunAt: null,
    lastOutputPath: null,
    lastError: null,
  },
  {
    id: 'com.knife.extract-audio',
    name: 'Extraer Audio (FFmpeg)',
    version: '0.1.0',
    description: 'Extrae audio desde video usando FFmpeg del sistema.',
    environmentType: 'system',
    environmentState: 'ready',
    registered: false,
    contextMenuLabel: 'Knife: Extraer Audio',
    targets: ['video/mp4', 'video/x-msvideo', 'video/quicktime', 'video/x-matroska'],
    path: 'D:\\DEV\\knife\\plugins\\com.knife.extract-audio',
    hasGui: true,
    lastRunAt: null,
    lastOutputPath: null,
    lastError: null,
  },
];

let demoPluginState = demoPlugins.map((plugin) => ({ ...plugin }));

export const isTauriRuntime = () => {
  return typeof window !== 'undefined' && Boolean((window as any).__TAURI_INTERNALS__?.invoke);
};

async function call<T>(command: string, args?: Record<string, unknown>, fallback?: T): Promise<T> {
  if (!isTauriRuntime()) {
    if (fallback !== undefined) return fallback;
    return {
      title: 'Modo demo',
      message: `Accion simulada: ${command}`,
      details: ['Ejecuta Knife Hub dentro de Tauri para aplicar cambios reales.'],
    } as T;
  }

  return invoke<T>(command, args);
}

export const getWindowLabel = () => {
  if (typeof window === 'undefined') return 'main';
  return (window as any).__TAURI_INTERNALS__?.metadata?.currentWindow?.label ?? 'main';
};

function demoResult(title: string, message: string, details: string[] = []): OperationResult {
  return { title, message, details };
}

function updateDemoPlugin(pluginId: string, update: (plugin: PluginSummary) => PluginSummary) {
  demoPluginState = demoPluginState.map((plugin) => (plugin.id === pluginId ? update(plugin) : plugin));
}

export const listInstalledPlugins = () =>
  call<PluginSummary[]>('list_installed_plugins', undefined, demoPluginState.map((plugin) => ({ ...plugin })));
export const getHubContext = () =>
  call<HubContext>('get_hub_context', undefined, {
    pluginsRoot: 'D:\\DEV\\knife\\plugins',
    cliPath: 'D:\\DEV\\knife\\target\\debug\\knife-cli.exe',
    pluginCount: demoPluginState.length,
  });
export const installPlugin = (sourcePath: string) =>
  call<OperationResult>(
    'install_plugin',
    { sourcePath },
    demoResult('Install plugin', 'Preview mode: local plugin installation is simulated.', [sourcePath]),
  );
export const uninstallPlugin = (pluginId: string) => {
  if (!isTauriRuntime()) {
    demoPluginState = demoPluginState.filter((plugin) => plugin.id !== pluginId);
    return Promise.resolve(demoResult('Tool uninstalled', 'Preview mode removed the tool from this session.', [pluginId]));
  }
  return call<OperationResult>('uninstall_plugin', { pluginId });
};
export const registerPlugin = (pluginId: string) => {
  if (!isTauriRuntime()) {
    updateDemoPlugin(pluginId, (plugin) => ({ ...plugin, registered: true }));
    return Promise.resolve(demoResult('Explorer action enabled', 'Preview mode enabled this tool for the session.', [pluginId]));
  }
  return call<OperationResult>('register_plugin_context_menu', { pluginId });
};
export const unregisterPlugin = (pluginId: string) => {
  if (!isTauriRuntime()) {
    updateDemoPlugin(pluginId, (plugin) => ({ ...plugin, registered: false }));
    return Promise.resolve(demoResult('Explorer action disabled', 'Preview mode disabled this tool for the session.', [pluginId]));
  }
  return call<OperationResult>('unregister_plugin_context_menu', { pluginId });
};
export const launchPluginGui = (pluginId: string) =>
  call<OperationResult>('launch_plugin_gui', { pluginId });
export const runPluginFromPath = (pluginId: string, filePath: string) => {
  if (!isTauriRuntime()) {
    const outputPath = filePath.replace(/(\.[^\\.]+)?$/, '_knife_output$1');
    updateDemoPlugin(pluginId, (plugin) => ({
      ...plugin,
      lastRunAt: new Date().toISOString(),
      lastOutputPath: outputPath,
      lastError: null,
    }));
    return Promise.resolve(
      demoResult('Tool run completed', 'Preview mode generated a simulated output.', [filePath, outputPath]),
    );
  }
  return call<OperationResult>('run_plugin_from_path', { pluginId, filePath });
};
export const closeOverlay = () => {
  if (!isTauriRuntime()) return Promise.resolve();
  return invoke<void>('close_overlay');
};
