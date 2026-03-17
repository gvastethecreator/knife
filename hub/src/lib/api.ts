import { invoke } from '@tauri-apps/api/core';
import type { HubContext, OperationResult, PluginSummary } from '../types';

export const listInstalledPlugins = () => invoke<PluginSummary[]>('list_installed_plugins');
export const getHubContext = () => invoke<HubContext>('get_hub_context');
export const installPlugin = (sourcePath: string) =>
  invoke<OperationResult>('install_plugin', { sourcePath });
export const uninstallPlugin = (pluginId: string) =>
  invoke<OperationResult>('uninstall_plugin', { pluginId });
export const registerPlugin = (pluginId: string) =>
  invoke<OperationResult>('register_plugin_context_menu', { pluginId });
export const unregisterPlugin = (pluginId: string) =>
  invoke<OperationResult>('unregister_plugin_context_menu', { pluginId });
export const launchPluginGui = (pluginId: string) =>
  invoke<OperationResult>('launch_plugin_gui', { pluginId });
export const closeOverlay = () => invoke<void>('close_overlay');
