import {
  Apps24Regular,
  Beaker24Regular,
  Box24Regular,
  CheckmarkCircle24Regular,
  ChevronRight24Regular,
  Delete24Regular,
  Dismiss24Regular,
  Document24Regular,
  DocumentText24Regular,
  FolderOpen24Regular,
  History24Regular,
  Image24Regular,
  Info24Regular,
  MusicNote224Regular,
  Open24Regular,
  Play24Regular,
  PlugConnected24Regular,
  Search24Regular,
  Settings24Regular,
  ShieldCheckmark24Regular,
  Table24Regular,
  Warning24Regular,
  Wrench24Regular,
} from '@fluentui/react-icons';
import { useEffect, useMemo, useState, type ComponentType } from 'react';
import { listen } from '@tauri-apps/api/event';
import {
  isPermissionGranted,
  requestPermission,
  sendNotification,
} from '@tauri-apps/plugin-notification';
import {
  closeOverlay,
  getHubContext,
  getWindowLabel,
  installPlugin,
  isTauriRuntime,
  launchPluginGui,
  listInstalledPlugins,
  registerPlugin,
  runPluginFromPath,
  uninstallPlugin,
  unregisterPlugin,
} from './lib/api';
import type { HubContext, OperationResult, OverlayPayload, PluginSummary } from './types';

const overlayWindowLabel = 'overlay';
const featuredPluginId = 'com.knife.fibo-rmbg';
const canaryPluginId = 'com.knife.echo';
const removeBackgroundPreview = new URL('./assets/remove-background-preview.png', import.meta.url).href;

const focusRingClass =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-300/70 focus-visible:ring-offset-2 focus-visible:ring-offset-knife-bg';
const buttonBase =
  `inline-flex min-h-9 items-center justify-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition-[background-color,border-color,color,box-shadow,transform] duration-150 ease-[var(--knife-ease-out)] active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-45 disabled:active:scale-100 motion-reduce:transition-none motion-reduce:active:scale-100 ${focusRingClass}`;
const primaryButtonClass =
  `${buttonBase} bg-sage-400 text-neutral-950 hover:bg-sage-300`;
const secondaryButtonClass =
  `${buttonBase} border border-knife-line bg-knife-controlStrong text-neutral-100 hover:border-knife-lineStrong hover:bg-knife-controlHover`;
const dangerButtonClass =
  `${buttonBase} border border-rose-400/25 bg-rose-500/10 text-rose-200 hover:border-rose-300/50 hover:bg-rose-500/15`;
const ghostButtonClass =
  `${buttonBase} text-neutral-300 hover:bg-knife-controlStrong hover:text-neutral-50`;

type ActivityItem = {
  id: string;
  title: string;
  message: string;
  details: string[];
  tone: 'info' | 'success' | 'error';
  pluginId?: string;
  outputPath?: string | null;
};

type ViewId = 'tools' | 'runs' | 'diagnostics' | 'settings';
type CategoryId = 'all' | 'images' | 'audio' | 'metadata' | 'other';

type ToolIcon = ComponentType<{ className?: string }>;

const tabs: Array<{ id: ViewId; label: string; icon: ToolIcon }> = [
  { id: 'tools', label: 'Tools', icon: Apps24Regular },
  { id: 'runs', label: 'Runs', icon: History24Regular },
  { id: 'diagnostics', label: 'Diagnostics', icon: ShieldCheckmark24Regular },
  { id: 'settings', label: 'Settings', icon: Settings24Regular },
];

const categoryFilters: Array<{ id: CategoryId; label: string }> = [
  { id: 'all', label: 'All' },
  { id: 'images', label: 'Images' },
  { id: 'audio', label: 'Audio' },
  { id: 'metadata', label: 'Metadata' },
];

function nowLabel() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatTargets(targets: string[]) {
  return targets
    .map((target) =>
      target
        .replace('image/', '.')
        .replace('video/', '.')
        .replace('audio/', '.')
        .replace('text/plain', '.txt'),
    )
    .join(', ');
}

function categoryForPlugin(plugin: PluginSummary): Exclude<CategoryId, 'all'> {
  const id = plugin.id.toLowerCase();
  const targets = plugin.targets.join(' ').toLowerCase();

  if (targets.includes('image/') || id.includes('image') || id.includes('rmbg')) return 'images';
  if (targets.includes('audio/') || targets.includes('video/') || id.includes('audio')) return 'audio';
  if (targets.includes('text/') || id.includes('echo') || id.includes('metadata')) return 'metadata';
  return 'other';
}

function categoryLabel(category: Exclude<CategoryId, 'all'>) {
  if (category === 'images') return 'Image tools';
  if (category === 'audio') return 'Audio';
  if (category === 'metadata') return 'Metadata';
  return 'Other tools';
}

function iconForPlugin(plugin: PluginSummary): ToolIcon {
  const category = categoryForPlugin(plugin);
  if (category === 'images') return Image24Regular;
  if (category === 'audio') return MusicNote224Regular;
  if (category === 'metadata') return DocumentText24Regular;
  return Box24Regular;
}

function pluginStatusLabel(plugin: PluginSummary) {
  if (plugin.registered) return 'Enabled';
  if (plugin.environmentState === 'missing') return 'Setup on first run';
  if (plugin.environmentState === 'setupPending') return 'Setup pending';
  return 'Not enabled';
}

function environmentLabel(plugin: PluginSummary) {
  if (plugin.environmentType === 'system') return 'Ready locally';
  if (plugin.environmentState === 'ready') return 'Ready locally';
  if (plugin.environmentState === 'setupPending') return 'Setup pending';
  if (plugin.environmentState === 'missing') return 'Setup on first run';
  return 'Unknown state';
}

function statusTone(plugin: PluginSummary) {
  if (plugin.registered) return 'border-sage-300/25 bg-sage-300/10 text-sage-200';
  if (plugin.environmentState === 'ready' || plugin.environmentType === 'system') {
    return 'border-amber-300/25 bg-amber-300/10 text-amber-200';
  }
  return 'border-neutral-500/25 bg-knife-control text-neutral-300';
}

function environmentTone(plugin: PluginSummary) {
  if (plugin.environmentState === 'ready' || plugin.environmentType === 'system') {
    return 'border-sage-300/25 bg-sage-300/10 text-sage-200';
  }
  if (plugin.environmentState === 'setupPending') {
    return 'border-amber-300/25 bg-amber-300/10 text-amber-200';
  }
  return 'border-neutral-500/25 bg-knife-control text-neutral-300';
}

function sampleOutputFor(plugin: PluginSummary) {
  if (plugin.lastOutputPath) return plugin.lastOutputPath;
  if (plugin.id.includes('rmbg')) return 'C:\\Users\\cristian\\Pictures\\photo-2024-06-23_no-bg.png';
  if (plugin.id.includes('audio')) return 'C:\\Users\\cristian\\Videos\\clip_audio.wav';
  return 'C:\\Users\\cristian\\Documents\\sample_knife.json';
}

function selectedRecentRows(plugin: PluginSummary, activity: ActivityItem[]) {
  const fromActivity = activity
    .filter((item) => item.pluginId === plugin.id || item.outputPath)
    .slice(0, 2)
    .map((item) => ({
      file: item.title.replace(/^\[[^\]]+\]\s*/, ''),
      status: item.tone === 'error' ? 'Failed' : 'Completed',
      output: item.outputPath ?? item.details.find((detail) => detail.includes(':\\')) ?? sampleOutputFor(plugin),
    }));

  if (fromActivity.length > 0) return fromActivity;

  if (plugin.lastError) {
    return [{ file: plugin.name, status: 'Needs review', output: plugin.lastError }];
  }

  return [
    {
      file: plugin.id.includes('rmbg') ? 'photo-2024-06-23.jpg' : 'sample.txt',
      status: plugin.lastOutputPath ? 'Completed' : 'Ready',
      output: sampleOutputFor(plugin),
    },
    {
      file: plugin.id.includes('audio') ? 'clip.mov' : 'screenshot.png',
      status: 'Completed',
      output: sampleOutputFor(plugin),
    },
  ];
}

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

function Badge({
  children,
  className,
  icon,
}: {
  children: string;
  className?: string;
  icon?: ToolIcon;
}) {
  const Icon = icon;
  return (
    <span className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-semibold tabular-nums ${className}`}>
      {Icon && <Icon aria-hidden="true" className="h-3.5 w-3.5" />}
      {children}
    </span>
  );
}

function Switch({
  checked,
  disabled,
  onClick,
  label,
}: {
  checked: boolean;
  disabled?: boolean;
  onClick: () => void;
  label: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
      className={`relative h-6 w-10 rounded-full border transition-[background-color,border-color,box-shadow] duration-150 ease-[var(--knife-ease-out)] ${focusRingClass} ${
        checked
          ? 'border-sage-300/40 bg-sage-400/80'
          : 'border-knife-lineStrong bg-neutral-950/70'
      } disabled:cursor-not-allowed disabled:opacity-50 motion-reduce:transition-none`}
    >
      <span
        className={`absolute left-1 top-1 h-4 w-4 rounded-full bg-white shadow-sm transition-transform duration-150 ease-[var(--knife-ease-out)] motion-reduce:transition-none ${
          checked ? 'translate-x-4' : 'translate-x-0'
        }`}
      />
    </button>
  );
}

function HubDashboard() {
  const [plugins, setPlugins] = useState<PluginSummary[]>([]);
  const [hubContext, setHubContext] = useState<HubContext | null>(null);
  const [installPath, setInstallPath] = useState('');
  const [testFilePath, setTestFilePath] = useState('');
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [activity, setActivity] = useState<ActivityItem[]>([]);
  const [filter, setFilter] = useState('');
  const [category, setCategory] = useState<CategoryId>('all');
  const [activeView, setActiveView] = useState<ViewId>('tools');
  const [selectedPluginId, setSelectedPluginId] = useState<string>(featuredPluginId);
  const [confirmBeforeRun, setConfirmBeforeRun] = useState(false);

  const selectedPlugin = useMemo(() => {
    return (
      plugins.find((plugin) => plugin.id === selectedPluginId) ??
      plugins.find((plugin) => plugin.id === featuredPluginId) ??
      plugins[0]
    );
  }, [plugins, selectedPluginId]);

  const canaryPlugin = useMemo(
    () => plugins.find((plugin) => plugin.id === canaryPluginId),
    [plugins],
  );

  const filteredPlugins = useMemo(() => {
    const term = filter.trim().toLowerCase();
    return plugins.filter((plugin) => {
      const matchesCategory = category === 'all' || categoryForPlugin(plugin) === category;
      const matchesTerm =
        !term ||
        [plugin.id, plugin.name, plugin.description ?? '', plugin.contextMenuLabel].some((value) =>
          value.toLowerCase().includes(term),
        );
      return matchesCategory && matchesTerm;
    });
  }, [plugins, filter, category]);

  const groupedPlugins = useMemo(() => {
    const groups: Array<{ category: Exclude<CategoryId, 'all'>; plugins: PluginSummary[] }> = [];
    for (const group of ['images', 'metadata', 'audio', 'other'] as Array<Exclude<CategoryId, 'all'>>) {
      const items = filteredPlugins.filter((plugin) => categoryForPlugin(plugin) === group);
      if (items.length > 0) groups.push({ category: group, plugins: items });
    }
    return groups;
  }, [filteredPlugins]);

  const readyCount = plugins.filter((plugin) => plugin.environmentState === 'ready' || plugin.environmentType === 'system').length;
  const registeredCount = plugins.filter((plugin) => plugin.registered).length;
  const healthLabel = plugins.length === 0 ? 'Loading tools' : `${readyCount}/${plugins.length} ready`;

  const appendActivity = (result: OperationResult, tone: ActivityItem['tone'] = 'success', pluginId?: string) => {
    const outputPath = result.details.find((detail) => detail.includes(':\\')) ?? null;
    setActivity((current) => [
      {
        id: `${Date.now()}-${result.title}`,
        title: `[${nowLabel()}] ${result.title}`,
        message: result.message,
        details: result.details,
        tone,
        pluginId,
        outputPath,
      },
      ...current,
    ].slice(0, 16));
  };

  const appendError = (error: unknown) => {
    const errorItem: ActivityItem = {
      id: `${Date.now()}-error`,
      title: `[${nowLabel()}] Error`,
      message: String(error),
      details: [],
      tone: 'error',
    };

    setActivity((current) => [
      errorItem,
      ...current,
    ].slice(0, 16));
  };

  const reload = async () => {
    const [pluginList, context] = await Promise.all([listInstalledPlugins(), getHubContext()]);
    setPlugins(pluginList);
    setHubContext(context);
    setSelectedPluginId((current) => {
      if (pluginList.some((plugin) => plugin.id === current)) return current;
      return pluginList.find((plugin) => plugin.id === featuredPluginId)?.id ?? pluginList[0]?.id ?? current;
    });
  };

  useEffect(() => {
    reload().catch(appendError);
  }, []);

  const runAction = async (
    busy: string,
    action: () => Promise<OperationResult>,
    options?: { pluginId?: string; tone?: ActivityItem['tone'] },
  ) => {
    setBusyKey(busy);
    try {
      const result = await action();
      appendActivity(result, options?.tone ?? 'success', options?.pluginId);
      await reload();
    } catch (error) {
      appendError(error);
    } finally {
      setBusyKey(null);
    }
  };

  const toggleRegistration = (plugin: PluginSummary) => {
    const action = plugin.registered ? unregisterPlugin : registerPlugin;
    return runAction(`${plugin.id}:toggle`, () => action(plugin.id), { pluginId: plugin.id });
  };

  const runPluginTest = (plugin: PluginSummary) => {
    const path = testFilePath.trim();
    if (confirmBeforeRun) {
      const confirmed = window.confirm(`Run ${plugin.name} on this file?\n\n${path}`);
      if (!confirmed) return;
    }
    return runAction(`${plugin.id}:run`, () => runPluginFromPath(plugin.id, path), { pluginId: plugin.id });
  };

  const uninstallWithConfirm = (plugin: PluginSummary) => {
    const confirmed = window.confirm(`Uninstall ${plugin.name}? Knife will also try to remove its Explorer menu entries.`);
    if (!confirmed) return;
    runAction(`${plugin.id}:uninstall`, () => uninstallPlugin(plugin.id), { pluginId: plugin.id });
  };

  return (
    <div className="min-h-screen bg-knife-bg text-neutral-100">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-sky-300 focus:px-3 focus:py-2 focus:text-sm focus:font-semibold focus:text-neutral-950"
      >
        Skip to main content
      </a>
      <header className="flex min-h-[62px] items-center justify-between border-b border-knife-line bg-knife-top px-3 lg:px-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-knife-line bg-knife-controlStrong text-lg font-bold text-sky-200">
            K
          </div>
          <div>
            <h1 className="text-base font-semibold tracking-tight">Knife Hub</h1>
            <p className="text-xs text-neutral-400">File workflow tools</p>
          </div>
        </div>

        <nav className="hidden h-full items-stretch gap-1 md:flex" aria-label="Primary">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const active = activeView === tab.id;
            return (
              <button
                key={tab.id}
                aria-current={active ? 'page' : undefined}
                className={`relative inline-flex min-w-24 items-center justify-center gap-1.5 px-3 text-xs font-semibold transition-[color,background-color] duration-150 ease-[var(--knife-ease-out)] ${focusRingClass} ${
                  active ? 'text-neutral-50' : 'text-neutral-400 hover:text-neutral-100'
                }`}
                onClick={() => setActiveView(tab.id)}
              >
                <Icon aria-hidden="true" className="h-4 w-4" />
                {tab.label}
                {active && <span className="absolute bottom-0 left-4 right-4 h-0.5 rounded-full bg-sky-400 transition-[transform,opacity] duration-150 ease-[var(--knife-ease-out)]" />}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <Badge className="hidden border-sage-300/25 bg-sage-300/10 text-sage-200 sm:inline-flex" icon={CheckmarkCircle24Regular}>
            {healthLabel}
          </Badge>
          <button
            className={ghostButtonClass}
            onClick={() => setActiveView('diagnostics')}
            aria-label="Open diagnostics"
            title="Diagnostics"
          >
            <Beaker24Regular aria-hidden="true" className="h-5 w-5" />
            <span className="hidden lg:inline">Doctor</span>
          </button>
          <button
            className={ghostButtonClass}
            onClick={() => setActiveView('settings')}
            aria-label="Open settings"
            title="Settings"
          >
            <Settings24Regular aria-hidden="true" className="h-5 w-5" />
          </button>
        </div>
      </header>

      <nav className="flex gap-1 overflow-x-auto border-b border-knife-line bg-knife-top px-2.5 py-1.5 md:hidden" aria-label="Primary mobile">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeView === tab.id;
          return (
            <button
              key={tab.id}
              aria-current={active ? 'page' : undefined}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-semibold transition-[background-color,color] duration-150 ease-[var(--knife-ease-out)] sm:gap-2 sm:px-3 ${focusRingClass} ${
                active ? 'bg-sky-400/20 text-sky-100' : 'text-neutral-400'
              }`}
              onClick={() => setActiveView(tab.id)}
            >
              <Icon aria-hidden="true" className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </nav>

      <div className="grid min-h-[calc(100vh-62px)] grid-cols-1 lg:grid-cols-[392px,minmax(0,1fr)]">
        <aside className="min-w-0 border-b border-knife-line bg-knife-sidebar p-3 lg:border-b-0 lg:border-r">
          <div className="relative">
            <Search24Regular className="pointer-events-none absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-neutral-500" />
            <input
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
              aria-label="Search tools"
              name="tool-search"
              type="search"
              autoComplete="off"
              spellCheck={false}
              placeholder="Search tools..."
              className={`h-9 w-full rounded-md border border-knife-line bg-knife-input pl-9 pr-3 text-xs text-neutral-100 outline-none placeholder:text-neutral-500 transition-[border-color,box-shadow,background-color] duration-150 ease-[var(--knife-ease-out)] focus:border-sky-300/60 ${focusRingClass}`}
            />
          </div>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {categoryFilters.map((item) => (
              <button
                key={item.id}
                aria-pressed={category === item.id}
                className={`rounded-md border px-2.5 py-1.5 text-xs font-semibold transition-[background-color,border-color,color,box-shadow,transform] duration-150 ease-[var(--knife-ease-out)] active:scale-[0.98] motion-reduce:transition-none motion-reduce:active:scale-100 ${focusRingClass} ${
                  category === item.id
                    ? 'border-sky-300/40 bg-sky-400/20 text-sky-100'
                    : 'border-knife-line bg-knife-control text-neutral-300 hover:border-knife-lineStrong hover:bg-knife-controlStrong'
                }`}
                onClick={() => setCategory(item.id)}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div className="mt-4 space-y-4">
            {groupedPlugins.map((group) => (
              <section key={group.category}>
                <h2 className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.16em] text-neutral-500">
                  {categoryLabel(group.category)}
                </h2>
                <div className="overflow-hidden rounded-xl border border-knife-lineSoft bg-knife-controlSubtle">
                  {group.plugins.map((plugin) => {
                    const Icon = iconForPlugin(plugin);
                    const selected = selectedPlugin?.id === plugin.id;
                    return (
                      <button
                        key={plugin.id}
                        aria-current={selected ? 'true' : undefined}
                        className={`grid w-full grid-cols-[38px,1fr,20px] items-center gap-2.5 border-b border-knife-lineSoft px-2.5 py-2.5 text-left transition-[background-color,border-color,box-shadow,transform] duration-150 ease-[var(--knife-ease-out)] last:border-b-0 hover:-translate-y-px motion-reduce:transition-none motion-reduce:hover:translate-y-0 ${focusRingClass} ${
                          selected
                            ? 'bg-sky-400/15 text-neutral-50 shadow-[inset_3px_0_0_rgba(125,211,252,0.8)] ring-1 ring-inset ring-sky-300/35'
                            : 'text-neutral-300 hover:bg-knife-control hover:shadow-[inset_3px_0_0_rgba(255,255,255,0.08)]'
                        }`}
                        onClick={() => {
                          setSelectedPluginId(plugin.id);
                          setActiveView('tools');
                        }}
                      >
                        <span className={`flex h-9 w-9 items-center justify-center rounded-md border ${
                          selected ? 'border-sky-300/30 bg-sky-300/15 text-sky-100' : 'border-knife-line bg-knife-control text-neutral-300'
                        }`}>
                          <Icon aria-hidden="true" className="h-5 w-5" />
                        </span>
                        <span className="min-w-0">
                          <span className="flex min-w-0 items-center gap-1.5">
                            <span className="truncate text-xs font-semibold">{plugin.name}</span>
                            <span className={`h-2 w-2 shrink-0 rounded-full ${plugin.registered ? 'bg-sage-300' : 'bg-amber-300'}`} />
                          </span>
                          <span className="mt-0.5 block truncate text-xs text-neutral-500">
                            {plugin.description || plugin.id}
                          </span>
                        </span>
                        <ChevronRight24Regular aria-hidden="true" className="h-4 w-4 text-neutral-500" />
                      </button>
                    );
                  })}
                </div>
              </section>
            ))}

            {filteredPlugins.length === 0 && (
              <div className="rounded-lg border border-dashed border-knife-line p-4 text-xs text-neutral-400">
                No tools match this search.
              </div>
            )}
          </div>

          <button
            className={`mt-4 flex w-full items-center gap-2.5 rounded-lg border border-dashed border-knife-line bg-knife-controlSubtle p-3 text-left text-neutral-300 transition-[background-color,border-color,box-shadow,transform] duration-150 ease-[var(--knife-ease-out)] hover:-translate-y-px hover:border-sky-300/30 hover:bg-sky-300/10 motion-reduce:transition-none motion-reduce:hover:translate-y-0 ${focusRingClass}`}
            onClick={() => setActiveView('settings')}
          >
            <PlugConnected24Regular aria-hidden="true" className="h-5 w-5 text-neutral-400" />
            <span>
              <span className="block text-xs font-semibold text-neutral-200">Install or discover tools</span>
              <span className="mt-0.5 block text-xs text-neutral-500">Add local plugins from Settings.</span>
            </span>
            <Open24Regular aria-hidden="true" className="ml-auto h-4 w-4" />
          </button>
        </aside>

        <main id="main-content" className="min-w-0 overflow-hidden bg-knife-bg p-4 lg:p-5" tabIndex={-1}>
          {activeView === 'tools' && selectedPlugin && (
            <ToolDetail
              activity={activity}
              busyKey={busyKey}
              canaryPlugin={canaryPlugin}
              plugin={selectedPlugin}
              testFilePath={testFilePath}
              onAdvanced={() => setActiveView('diagnostics')}
              onConfigure={() => runAction(`${selectedPlugin.id}:launch`, () => launchPluginGui(selectedPlugin.id), { pluginId: selectedPlugin.id })}
              onFilePathChange={setTestFilePath}
              onRunCanary={() => canaryPlugin && runPluginTest(canaryPlugin)}
              onRunTool={() => runPluginTest(selectedPlugin)}
              onToggleExplorer={() => toggleRegistration(selectedPlugin)}
              onUninstall={() => uninstallWithConfirm(selectedPlugin)}
              onViewRuns={() => setActiveView('runs')}
            />
          )}

          {activeView === 'runs' && (
            <RunsView
              activity={activity}
              canaryPlugin={canaryPlugin}
              onRunCanary={() => canaryPlugin && runPluginTest(canaryPlugin)}
              testFilePath={testFilePath}
              onFilePathChange={setTestFilePath}
            />
          )}

          {activeView === 'diagnostics' && (
            <DiagnosticsView
              hubContext={hubContext}
              plugins={plugins}
              readyCount={readyCount}
              registeredCount={registeredCount}
              onRefresh={() => reload()}
            />
          )}

          {activeView === 'settings' && (
            <SettingsView
              busyKey={busyKey}
              confirmBeforeRun={confirmBeforeRun}
              installPath={installPath}
              onConfirmBeforeRunChange={setConfirmBeforeRun}
              onInstall={() =>
                runAction('install', async () => {
                  const result = await installPlugin(installPath.trim());
                  setInstallPath('');
                  return result;
                })
              }
              onInstallPathChange={setInstallPath}
            />
          )}
        </main>
      </div>
    </div>
  );
}

function ToolDetail({
  activity,
  busyKey,
  canaryPlugin,
  plugin,
  testFilePath,
  onAdvanced,
  onConfigure,
  onFilePathChange,
  onRunCanary,
  onRunTool,
  onToggleExplorer,
  onUninstall,
  onViewRuns,
}: {
  activity: ActivityItem[];
  busyKey: string | null;
  canaryPlugin?: PluginSummary;
  plugin: PluginSummary;
  testFilePath: string;
  onAdvanced: () => void;
  onConfigure: () => void;
  onFilePathChange: (value: string) => void;
  onRunCanary: () => void;
  onRunTool: () => void;
  onToggleExplorer: () => void;
  onUninstall: () => void;
  onViewRuns: () => void;
}) {
  const Icon = iconForPlugin(plugin);
  const recentRows = selectedRecentRows(plugin, activity);
  const isImageTool = categoryForPlugin(plugin) === 'images';
  const toggleBusy = busyKey === `${plugin.id}:toggle`;
  const runBusy = busyKey === `${plugin.id}:run`;

  return (
    <div className="mx-auto max-w-6xl">
      <section className="border-b border-knife-line pb-5">
        <div className={`grid gap-4 xl:items-start ${isImageTool ? 'xl:grid-cols-[minmax(0,1fr),360px]' : 'xl:grid-cols-[minmax(0,1fr),auto]'}`}>
          <div className="flex min-w-0 flex-col gap-3 sm:flex-row">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl border border-knife-line bg-knife-controlStrong text-sky-100 sm:h-16 sm:w-16">
              <Icon aria-hidden="true" className="h-8 w-8 sm:h-9 sm:w-9" />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="min-w-0 text-balance break-words text-xl font-semibold tracking-tight text-neutral-50 sm:text-2xl">{plugin.name}</h2>
                <Badge className={statusTone(plugin)} icon={plugin.registered ? CheckmarkCircle24Regular : Warning24Regular}>
                  {pluginStatusLabel(plugin)}
                </Badge>
                <Badge className={environmentTone(plugin)} icon={CheckmarkCircle24Regular}>
                  {environmentLabel(plugin)}
                </Badge>
              </div>
              <p className="mt-2 max-w-2xl text-pretty text-xs leading-5 text-neutral-400">
                {plugin.description || 'Run this local file workflow from Windows Explorer or directly from Knife.'}
              </p>
            </div>
          </div>

          <div className="flex min-w-0 flex-col gap-3 xl:items-end">
            <div className="flex flex-wrap gap-2 xl:justify-end">
              <button className={secondaryButtonClass} disabled={!plugin.hasGui || busyKey === `${plugin.id}:launch`} onClick={onConfigure}>
                <Wrench24Regular aria-hidden="true" className="h-5 w-5" />
                Configure
              </button>
              <button className={ghostButtonClass} onClick={onAdvanced}>
                Advanced
                <Open24Regular aria-hidden="true" className="h-4 w-4" />
              </button>
            </div>
            {isImageTool && (
              <div className="w-full overflow-hidden rounded-lg border border-knife-line bg-neutral-950/25 shadow-[0_0_0_1px_rgba(255,255,255,0.04)]">
                <img
                  src={removeBackgroundPreview}
                  alt="Before and after background removal preview"
                  width={1680}
                  height={960}
                  decoding="async"
                  className="h-28 w-full object-cover outline outline-1 -outline-offset-1 outline-knife-media sm:h-32"
                />
              </div>
            )}
          </div>
        </div>
      </section>

      <div className="mt-5 space-y-5">
        <section className="rounded-lg border border-knife-line bg-knife-panel">
          <div className="grid gap-3 p-4 xl:grid-cols-[1fr,auto] xl:items-center">
            <div className="flex gap-3">
              <StepNumber>1</StepNumber>
              <div>
                <h3 className="text-balance text-base font-semibold">Use from Explorer</h3>
                <p className="mt-0.5 text-pretty text-xs text-neutral-400">Add this action to the Windows Explorer context menu.</p>
              </div>
            </div>
            <div className="flex items-center gap-3 justify-self-start xl:justify-self-end">
              <span className="text-xs font-semibold text-neutral-300">
                {plugin.registered ? 'Enabled' : 'Not enabled'}
              </span>
              <Switch
                checked={plugin.registered}
                disabled={toggleBusy}
                label={`${plugin.registered ? 'Disable' : 'Enable'} ${plugin.name} in Explorer`}
                onClick={onToggleExplorer}
              />
            </div>
          </div>

          <div className="grid border-t border-knife-line xl:grid-cols-[minmax(240px,1fr),1fr,auto]">
            <FieldBlock label="Context menu label">
              <div className="flex h-9 items-center justify-between rounded-md border border-knife-line bg-knife-input px-2.5 text-xs text-neutral-200">
                <span className="truncate">{plugin.contextMenuLabel}</span>
                <Wrench24Regular aria-hidden="true" className="h-4 w-4 text-neutral-500" />
              </div>
            </FieldBlock>
            <FieldBlock label="Supported file types">
              <div className="flex flex-wrap gap-2">
                {formatTargets(plugin.targets).split(', ').slice(0, 7).map((target) => (
                  <span key={target} className="rounded-md border border-knife-line bg-knife-control px-2 py-1.5 text-xs text-neutral-300">
                    {target}
                  </span>
                ))}
              </div>
            </FieldBlock>
            <div className="flex items-end border-t border-knife-line p-3 xl:border-l xl:border-t-0">
              <button className={plugin.registered ? secondaryButtonClass : primaryButtonClass} disabled={toggleBusy} onClick={onToggleExplorer}>
                {plugin.registered ? <Dismiss24Regular aria-hidden="true" className="h-5 w-5" /> : <CheckmarkCircle24Regular aria-hidden="true" className="h-5 w-5" />}
                {plugin.registered ? 'Remove from Explorer' : 'Enable in Explorer'}
              </button>
            </div>
          </div>
        </section>

        <section className="rounded-lg border border-knife-line bg-knife-panel">
          <div className="grid gap-3 p-4 xl:grid-cols-[1fr,auto] xl:items-center">
            <div className="flex gap-3">
              <StepNumber>2</StepNumber>
              <div>
                <h3 className="text-balance text-base font-semibold">Try now</h3>
                <p className="mt-0.5 text-pretty text-xs text-neutral-400">Run this tool on a file to verify the result before using Explorer.</p>
              </div>
            </div>
            <Badge className={environmentTone(plugin)} icon={CheckmarkCircle24Regular}>
              {environmentLabel(plugin)}
            </Badge>
          </div>

          <div className="grid gap-2.5 border-t border-knife-line p-3 xl:grid-cols-[1fr,auto,auto]">
            <div className="relative">
              <input
                value={testFilePath}
                onChange={(event) => onFilePathChange(event.target.value)}
                aria-label={`File path to run with ${plugin.name}`}
                name="test-file-path"
                type="text"
                autoComplete="off"
                spellCheck={false}
                placeholder="Paste an absolute file path"
                className={`h-10 w-full rounded-md border border-knife-line bg-knife-input px-2.5 pr-10 text-xs text-neutral-100 outline-none placeholder:text-neutral-500 transition-[border-color,box-shadow,background-color] duration-150 ease-[var(--knife-ease-out)] focus:border-sky-300/60 ${focusRingClass}`}
              />
              <FolderOpen24Regular aria-hidden="true" className="pointer-events-none absolute right-3 top-1/2 h-5 w-5 -translate-y-1/2 text-neutral-500" />
            </div>
            <button className={primaryButtonClass} disabled={!testFilePath.trim() || runBusy} onClick={onRunTool}>
              <Play24Regular aria-hidden="true" className="h-5 w-5" />
              Run
            </button>
            {canaryPlugin && (
              <button className={secondaryButtonClass} disabled={!testFilePath.trim() || busyKey === `${canaryPlugin.id}:run`} onClick={onRunCanary}>
                <Beaker24Regular aria-hidden="true" className="h-5 w-5" />
                Canary
              </button>
            )}
          </div>
        </section>

        <section className="rounded-lg border border-knife-line bg-knife-panel">
          <div className="flex items-center justify-between gap-3 p-4">
            <div className="flex gap-3">
              <StepNumber>3</StepNumber>
              <div>
                <h3 className="text-balance text-base font-semibold">Recent results</h3>
                <p className="mt-0.5 text-pretty text-xs text-neutral-400">Latest executions and output locations for this tool.</p>
              </div>
            </div>
            <button className={ghostButtonClass} onClick={onViewRuns} aria-label="View all runs">
              View all runs
              <ChevronRight24Regular aria-hidden="true" className="h-4 w-4" />
            </button>
          </div>

          <div className="overflow-x-auto border-t border-knife-line">
            <div className="min-w-0 md:min-w-[760px]">
              <div className="hidden grid-cols-[1fr,150px,minmax(220px,1.2fr),40px] border-b border-knife-line px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-neutral-500 md:grid">
                <span>File</span>
                <span>Status</span>
                <span>Output</span>
                <span />
              </div>
              {recentRows.map((row) => (
                <div key={`${row.file}-${row.output}`} className="grid grid-cols-1 gap-1.5 border-b border-knife-lineSoft px-3 py-3 text-xs last:border-b-0 md:grid-cols-[1fr,150px,minmax(220px,1.2fr),40px] md:items-center md:gap-0">
                  <span className="flex min-w-0 items-center gap-2 text-neutral-200">
                    <Document24Regular aria-hidden="true" className="h-5 w-5 shrink-0 text-neutral-500" />
                    <span className="truncate">{row.file}</span>
                  </span>
                  <span className={`flex items-center gap-2 ${row.status === 'Failed' ? 'text-rose-200' : 'text-sage-200'}`}>
                    {row.status === 'Failed' ? <Warning24Regular aria-hidden="true" className="h-4 w-4" /> : <CheckmarkCircle24Regular aria-hidden="true" className="h-4 w-4" />}
                    {row.status}
                  </span>
                  <span className="truncate font-mono text-xs text-neutral-400">{row.output}</span>
                  <button className={`flex h-8 w-8 items-center justify-center rounded-md text-neutral-400 transition-[background-color,color,box-shadow,transform] duration-150 ease-[var(--knife-ease-out)] hover:bg-knife-controlStrong hover:text-neutral-100 active:scale-[0.98] md:justify-self-start ${focusRingClass}`} aria-label={`Open output for ${row.file}`} title="Open output">
                    <FolderOpen24Regular aria-hidden="true" className="h-5 w-5" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </section>

        <footer className="flex flex-wrap items-center justify-between gap-2.5 border-t border-knife-line pt-4">
          <button className={secondaryButtonClass} disabled={!plugin.hasGui || busyKey === `${plugin.id}:launch`} onClick={onConfigure}>
            <Settings24Regular aria-hidden="true" className="h-5 w-5" />
            Configure
          </button>
          <div className="flex flex-wrap gap-2">
            <button className={ghostButtonClass} onClick={onAdvanced}>
              Advanced
              <Open24Regular aria-hidden="true" className="h-4 w-4" />
            </button>
            <button className={dangerButtonClass} disabled={busyKey === `${plugin.id}:uninstall`} onClick={onUninstall}>
              <Delete24Regular aria-hidden="true" className="h-5 w-5" />
              Uninstall
            </button>
          </div>
        </footer>
      </div>
    </div>
  );
}

function StepNumber({ children }: { children: string }) {
  return (
    <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-sky-300/35 bg-sky-300/15 text-xs font-semibold text-sky-100">
      {children}
    </span>
  );
}

function FieldBlock({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="border-t border-knife-line p-3 xl:border-t-0 xl:border-l first:xl:border-l-0">
      <div className="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-neutral-500">{label}</div>
      {children}
    </div>
  );
}

function RunsView({
  activity,
  canaryPlugin,
  onFilePathChange,
  onRunCanary,
  testFilePath,
}: {
  activity: ActivityItem[];
  canaryPlugin?: PluginSummary;
  onFilePathChange: (value: string) => void;
  onRunCanary: () => void;
  testFilePath: string;
}) {
  return (
    <div className="mx-auto max-w-6xl">
      <ViewHeader
        eyebrow="Runs"
        title="Recent workflow activity"
        description="Track local executions, smoke checks, and output locations without mixing them into the tool setup screen."
      />

      <section className="mt-4 rounded-lg border border-knife-line bg-knife-panel">
        <div className="grid gap-2.5 p-3 lg:grid-cols-[1fr,auto]">
          <input
            value={testFilePath}
            onChange={(event) => onFilePathChange(event.target.value)}
            aria-label="File path for canary run"
            name="canary-file-path"
            type="text"
            autoComplete="off"
            spellCheck={false}
            placeholder="Paste a file path and run the canary"
            className={`h-9 rounded-md border border-knife-line bg-knife-input px-2.5 text-xs outline-none placeholder:text-neutral-500 transition-[border-color,box-shadow,background-color] duration-150 ease-[var(--knife-ease-out)] focus:border-sky-300/60 ${focusRingClass}`}
          />
          <button className={secondaryButtonClass} disabled={!canaryPlugin || !testFilePath.trim()} onClick={onRunCanary}>
            <Beaker24Regular aria-hidden="true" className="h-5 w-5" />
            Run Canary
          </button>
        </div>
      </section>

      <section className="mt-4 overflow-x-auto rounded-lg border border-knife-line bg-knife-panel">
        <div className="min-w-0 md:min-w-[620px]">
          <div className="hidden grid-cols-[150px,1fr,120px] border-b border-knife-line px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-neutral-500 md:grid">
            <span>Time</span>
            <span>Event</span>
            <span>Status</span>
          </div>
          {activity.length > 0 ? (
            activity.map((item) => (
              <div key={item.id} className="grid grid-cols-1 gap-1.5 border-b border-knife-lineSoft px-3 py-3 text-xs last:border-b-0 md:grid-cols-[150px,1fr,120px] md:gap-3">
                <span className="text-neutral-500">{item.title.match(/\[([^\]]+)\]/)?.[1] ?? 'Now'}</span>
                <span>
                  <span className="block font-semibold text-neutral-100">{item.title.replace(/^\[[^\]]+\]\s*/, '')}</span>
                  <span className="mt-1 block text-neutral-400">{item.message}</span>
                </span>
                <span className={item.tone === 'error' ? 'text-rose-200' : 'text-sage-200'}>
                  {item.tone === 'error' ? 'Failed' : 'Completed'}
                </span>
              </div>
            ))
          ) : (
            <div className="p-5 text-xs text-neutral-400">No runs in this session yet.</div>
          )}
        </div>
      </section>
    </div>
  );
}

function DiagnosticsView({
  hubContext,
  onRefresh,
  plugins,
  readyCount,
  registeredCount,
}: {
  hubContext: HubContext | null;
  onRefresh: () => void;
  plugins: PluginSummary[];
  readyCount: number;
  registeredCount: number;
}) {
  return (
    <div className="mx-auto max-w-6xl">
      <ViewHeader
        eyebrow="Diagnostics"
        title="Environment and integration health"
        description="Advanced runtime details live here, away from the main tool workflow."
        action={<button className={secondaryButtonClass} onClick={onRefresh}>Refresh</button>}
      />

      <div className="mt-4 grid gap-3 xl:grid-cols-3">
        <HealthTile label="Installed tools" value={String(plugins.length)} detail="Loaded from the plugins root." />
        <HealthTile label="Ready locally" value={`${readyCount}/${plugins.length || 0}`} detail="System or prepared environments." />
        <HealthTile label="Explorer actions" value={`${registeredCount}/${plugins.length || 0}`} detail="Registered context menu entries." />
      </div>

      <section className="mt-4 rounded-lg border border-knife-line bg-knife-panel">
        <div className="border-b border-knife-line p-4">
          <h3 className="text-base font-semibold">Runtime paths</h3>
          <p className="mt-0.5 text-xs text-neutral-400">Useful for development and packaging checks.</p>
        </div>
        <div className="grid gap-0 md:grid-cols-2">
          <PathRow label="Plugins root" value={hubContext?.pluginsRoot ?? 'Loading...'} />
          <PathRow label="CLI bridge" value={hubContext?.cliPath ?? 'Loading...'} />
        </div>
      </section>

      <section className="mt-4 rounded-lg border border-knife-line bg-knife-panel">
        <div className="border-b border-knife-line p-4">
          <h3 className="text-base font-semibold">Suggested checks</h3>
          <p className="mt-0.5 text-xs text-neutral-400">Run these from the repository when validating a release candidate.</p>
        </div>
        <div className="divide-y divide-knife-lineSoft text-xs">
          {[
            '.\\scripts\\knife-doctor.ps1',
            '.\\scripts\\knife-doctor.ps1 -Full',
            'bun run typecheck',
          ].map((command) => (
            <div key={command} className="flex items-center gap-2.5 px-4 py-3">
              <Table24Regular aria-hidden="true" className="h-5 w-5 text-neutral-500" />
              <code className="font-mono text-neutral-300">{command}</code>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function SettingsView({
  busyKey,
  confirmBeforeRun,
  installPath,
  onConfirmBeforeRunChange,
  onInstall,
  onInstallPathChange,
}: {
  busyKey: string | null;
  confirmBeforeRun: boolean;
  installPath: string;
  onConfirmBeforeRunChange: (value: boolean) => void;
  onInstall: () => void;
  onInstallPathChange: (value: string) => void;
}) {
  return (
    <div className="mx-auto max-w-5xl">
      <ViewHeader
        eyebrow="Settings"
        title="Hub preferences"
        description="Keep the main Tools view focused. Installation and global behavior live here."
      />

      <section className="mt-4 rounded-lg border border-knife-line bg-knife-panel">
        <div className="border-b border-knife-line p-4">
          <h3 className="text-base font-semibold">Install local plugin</h3>
          <p className="mt-0.5 text-xs text-neutral-400">Add a plugin folder or ZIP while the catalog flow is still local-first.</p>
        </div>
        <div className="grid gap-2.5 p-4 lg:grid-cols-[1fr,auto]">
          <input
            value={installPath}
            onChange={(event) => onInstallPathChange(event.target.value)}
            aria-label="Local plugin folder or ZIP path"
            name="install-plugin-path"
            type="text"
            autoComplete="off"
            spellCheck={false}
            placeholder="Path to plugin folder or ZIP"
            className={`h-9 rounded-md border border-knife-line bg-knife-input px-2.5 text-xs outline-none placeholder:text-neutral-500 transition-[border-color,box-shadow,background-color] duration-150 ease-[var(--knife-ease-out)] focus:border-sky-300/60 ${focusRingClass}`}
          />
          <button className={secondaryButtonClass} disabled={!installPath.trim() || busyKey === 'install'} onClick={onInstall}>
            <PlugConnected24Regular aria-hidden="true" className="h-5 w-5" />
            Install
          </button>
        </div>
      </section>

      <section className="mt-4 rounded-lg border border-knife-line bg-knife-panel">
        <div className="divide-y divide-knife-lineSoft">
          <SettingRow
            description="Ask before running tools directly from the Hub."
            label="Confirm before manual runs"
            value={confirmBeforeRun}
            onChange={onConfirmBeforeRunChange}
          />
          <SettingRow
            description="Use the compact gray workbench as the default Hub theme."
            label="Dark gray workbench"
            value
            onChange={() => undefined}
          />
        </div>
      </section>
    </div>
  );
}

function ViewHeader({
  action,
  description,
  eyebrow,
  title,
}: {
  action?: React.ReactNode;
  description: string;
  eyebrow: string;
  title: string;
}) {
  return (
    <div className="flex flex-col gap-3 border-b border-knife-line pb-4 lg:flex-row lg:items-end lg:justify-between">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-sky-300">{eyebrow}</p>
        <h2 className="mt-1.5 text-balance text-2xl font-semibold tracking-tight text-neutral-50">{title}</h2>
        <p className="mt-1.5 max-w-2xl text-pretty text-xs leading-5 text-neutral-400">{description}</p>
      </div>
      {action}
    </div>
  );
}

function HealthTile({ detail, label, value }: { detail: string; label: string; value: string }) {
  return (
    <div className="rounded-lg border border-knife-line bg-knife-panel p-4">
      <p className="text-xs text-neutral-400">{label}</p>
      <p className="mt-1.5 text-2xl font-semibold tabular-nums text-neutral-50">{value}</p>
      <p className="mt-1.5 text-pretty text-xs text-neutral-500">{detail}</p>
    </div>
  );
}

function PathRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="border-b border-knife-lineSoft p-4 md:border-b-0 md:border-r md:last:border-r-0">
      <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-neutral-500">{label}</p>
      <p className="mt-1.5 break-all font-mono text-xs text-neutral-300">{value}</p>
    </div>
  );
}

function SettingRow({
  description,
  label,
  onChange,
  value,
}: {
  description: string;
  label: string;
  onChange: (value: boolean) => void;
  value: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-4 p-4">
      <div>
        <h3 className="text-sm font-semibold text-neutral-100">{label}</h3>
        <p className="mt-0.5 text-pretty text-xs text-neutral-500">{description}</p>
      </div>
      <Switch checked={value} label={label} onClick={() => onChange(!value)} />
    </div>
  );
}

function OverlayToast() {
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

function App() {
  const windowLabel = useMemo(() => getWindowLabel(), []);
  const browserOverlayPreview = useMemo(() => {
    if (isTauriRuntime() || typeof window === 'undefined') return false;
    return new URLSearchParams(window.location.search).get('window') === overlayWindowLabel;
  }, []);

  if (windowLabel === overlayWindowLabel || browserOverlayPreview) {
    return <OverlayToast />;
  }

  return <HubDashboard />;
}

export default App;
