import { invoke } from '@tauri-apps/api/core';
import type { HubContext, OperationResult, PluginSummary } from '../types';
import { isTauriRuntime } from './runtime';

const demoPlugins: PluginSummary[] = [
  {
    id: 'com.knife.fibo-rmbg',
    name: 'Remove Background (RMBG Suite)',
    version: '0.1.0',
    description: 'Removes the background with local RMBG models and writes a PNG next to the original file.',
    environmentType: 'python',
    environmentState: 'missing',
    registered: false,
    contextMenuLabel: 'Knife: Remove Background (RMBG Suite)',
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
    description: 'Lightweight canary that writes a metadata JSON file to test Knife without heavy dependencies.',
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
    name: 'Extract Audio (FFmpeg)',
    version: '0.1.0',
    description: 'Extracts audio from video with the system FFmpeg installation.',
    environmentType: 'system',
    environmentState: 'ready',
    registered: false,
    contextMenuLabel: 'Knife: Extract Audio',
    targets: ['video/mp4', 'video/x-msvideo', 'video/quicktime', 'video/x-matroska'],
    path: 'D:\\DEV\\knife\\plugins\\com.knife.extract-audio',
    hasGui: true,
    lastRunAt: null,
    lastOutputPath: null,
    lastError: null,
  },
];

let demoPluginState = demoPlugins.map((plugin) => ({ ...plugin }));

async function call<T>(command: string, args?: Record<string, unknown>, fallback?: T): Promise<T> {
  if (!isTauriRuntime()) {
    if (fallback !== undefined) return fallback;
    return {
      title: 'Demo mode',
      message: `Simulated action: ${command}`,
      details: ['Run Knife Hub inside Tauri to apply real changes.'],
    } as T;
  }

  return invoke<T>(command, args);
}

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
