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
  History24Regular,
  Image24Regular,
  MusicNote224Regular,
  Open24Regular,
  Play24Regular,
  PlugConnected24Regular,
  Search24Regular,
  Settings24Regular,
  ShieldCheckmark24Regular,
  Warning24Regular,
  Wrench24Regular,
} from '@fluentui/react-icons';
import { lazy, Suspense, useEffect, useMemo, useState, type ComponentType } from 'react';
import {
  getHubContext,
  installPlugin,
  launchPluginGui,
  listInstalledPlugins,
  registerPlugin,
  runPluginFromPath,
  uninstallPlugin,
  unregisterPlugin,
} from './lib/api';
import { Switch } from './components/Switch';
import { nowLabel, recentRowsForPlugin, type ActivityItem } from './domain/activity';
import {
  categoryFilters,
  categoryForPlugin,
  categoryLabel,
  environmentLabel,
  formatTargets,
  pluginStatusLabel,
  type CategoryId,
} from './domain/catalog';
import {
  dangerButtonClass,
  focusRingClass,
  ghostButtonClass,
  primaryButtonClass,
  secondaryButtonClass,
} from './ui/styles';
import type { HubContext, OperationResult, PluginSummary } from './types';

const featuredPluginId = 'com.knife.fibo-rmbg';
const canaryPluginId = 'com.knife.echo';
const removeBackgroundPreview = new URL('./assets/remove-background-preview.webp', import.meta.url).href;
const RunsView = lazy(() => import('./views/RunsView'));
const DiagnosticsView = lazy(() => import('./views/DiagnosticsView'));
const SettingsView = lazy(() => import('./views/SettingsView'));

type ViewId = 'tools' | 'runs' | 'diagnostics' | 'settings';

type ToolIcon = ComponentType<{ className?: string }>;

function isAbsoluteWindowsPath(value: string) {
  return /^(?:[a-zA-Z]:[\\/]|\\\\[^\\/]+[\\/][^\\/]+)/.test(value.trim());
}

const tabs: Array<{ id: ViewId; label: string; icon: ToolIcon }> = [
  { id: 'tools', label: 'Tools', icon: Apps24Regular },
  { id: 'runs', label: 'Runs', icon: History24Regular },
  { id: 'diagnostics', label: 'Diagnostics', icon: ShieldCheckmark24Regular },
  { id: 'settings', label: 'Settings', icon: Settings24Regular },
];


function iconForPlugin(plugin: PluginSummary): ToolIcon {
  const category = categoryForPlugin(plugin);
  if (category === 'images') return Image24Regular;
  if (category === 'audio') return MusicNote224Regular;
  if (category === 'metadata') return DocumentText24Regular;
  return Box24Regular;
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
  const [mobileCatalogOpen, setMobileCatalogOpen] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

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

  const appendActivity = (
    result: OperationResult,
    tone: ActivityItem['tone'] = 'success',
    options?: { kind?: ActivityItem['kind']; pluginId?: string },
  ) => {
    const kind = options?.kind ?? 'operation';
    const outputPath = kind === 'run'
      ? [...result.details].reverse().find((detail) => detail.includes(':\\')) ?? null
      : null;
    setActivity((current) => [
      {
        id: `${Date.now()}-${result.title}`,
        kind,
        title: `[${nowLabel()}] ${result.title}`,
        message: result.message,
        details: result.details,
        tone,
        pluginId: options?.pluginId,
        outputPath,
      },
      ...current,
    ].slice(0, 16));
  };

  const appendError = (
    error: unknown,
    options?: { kind?: ActivityItem['kind']; pluginId?: string },
  ) => {
    const errorItem: ActivityItem = {
      id: `${Date.now()}-error`,
      kind: options?.kind ?? 'operation',
      title: `[${nowLabel()}] Error`,
      message: String(error),
      details: [],
      tone: 'error',
      pluginId: options?.pluginId,
    };

    setActivity((current) => [
      errorItem,
      ...current,
    ].slice(0, 16));
  };

  const reload = async () => {
    try {
      const [pluginList, context] = await Promise.all([listInstalledPlugins(), getHubContext()]);
      setPlugins(pluginList);
      setHubContext(context);
      setLoadError(null);
      setSelectedPluginId((current) => {
        if (pluginList.some((plugin) => plugin.id === current)) return current;
        return pluginList.find((plugin) => plugin.id === featuredPluginId)?.id ?? pluginList[0]?.id ?? current;
      });
    } catch (error) {
      setLoadError(String(error));
      throw error;
    }
  };

  useEffect(() => {
    reload().catch(appendError);
  }, []);

  const runAction = async (
    busy: string,
    action: () => Promise<OperationResult>,
    options?: { kind?: ActivityItem['kind']; pluginId?: string; tone?: ActivityItem['tone'] },
  ) => {
    setBusyKey(busy);
    try {
      const result = await action();
      appendActivity(result, options?.tone ?? 'success', options);
      try {
        await reload();
      } catch (error) {
        appendError(error);
      }
    } catch (error) {
      appendError(error, options);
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
    if (!isAbsoluteWindowsPath(path)) return;
    if (confirmBeforeRun) {
      const confirmed = window.confirm(`Run ${plugin.name} on this file?\n\n${path}`);
      if (!confirmed) return;
    }
    return runAction(`${plugin.id}:run`, () => runPluginFromPath(plugin.id, path), {
      kind: 'run',
      pluginId: plugin.id,
    });
  };

  const uninstallWithConfirm = (plugin: PluginSummary) => {
    const confirmed = window.confirm(`Uninstall ${plugin.name}? Knife will also try to remove its Explorer menu entries.`);
    if (!confirmed) return;
    runAction(`${plugin.id}:uninstall`, () => uninstallPlugin(plugin.id), { pluginId: plugin.id });
  };

  const SelectedPluginIcon = selectedPlugin ? iconForPlugin(selectedPlugin) : Apps24Regular;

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
          <span className="hidden sm:inline-flex">
            <Badge className="border-sage-300/25 bg-sage-300/10 text-sage-200" icon={CheckmarkCircle24Regular}>
              {healthLabel}
            </Badge>
          </span>
          <button
            className={ghostButtonClass}
            onClick={() => {
              setActiveView('diagnostics');
              setMobileCatalogOpen(false);
            }}
            aria-label="Open diagnostics"
            title="Diagnostics"
          >
            <Beaker24Regular aria-hidden="true" className="h-5 w-5" />
            <span className="hidden lg:inline">Doctor</span>
          </button>
          <button
            className={ghostButtonClass}
            onClick={() => {
              setActiveView('settings');
              setMobileCatalogOpen(false);
            }}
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
              onClick={() => {
                setActiveView(tab.id);
                setMobileCatalogOpen(false);
              }}
            >
              <Icon aria-hidden="true" className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </nav>

      <div className="grid min-h-[calc(100vh-62px)] grid-cols-1 lg:grid-cols-[392px_minmax(0,1fr)]">
        <aside className="min-w-0 border-b border-knife-line bg-knife-sidebar p-3 lg:border-b-0 lg:border-r">
          <button
            type="button"
            className={`flex w-full items-center gap-2.5 rounded-lg border border-knife-line bg-knife-controlSubtle p-2.5 text-left lg:hidden ${focusRingClass}`}
            aria-controls="mobile-tool-catalog"
            aria-expanded={mobileCatalogOpen}
            onClick={() => setMobileCatalogOpen((open) => !open)}
          >
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-knife-line bg-knife-control text-sky-100">
              <SelectedPluginIcon aria-hidden="true" className="h-5 w-5" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block text-[11px] font-semibold uppercase tracking-[0.14em] text-neutral-500">Selected tool</span>
              <span className="block truncate text-xs font-semibold text-neutral-100">{selectedPlugin?.name ?? 'Loading tools...'}</span>
            </span>
            <span className="text-xs font-semibold text-sky-200">Browse</span>
            <ChevronRight24Regular aria-hidden="true" className={`h-4 w-4 text-neutral-400 transition-transform motion-reduce:transition-none ${mobileCatalogOpen ? 'rotate-90' : ''}`} />
          </button>

          <div id="mobile-tool-catalog" className={`${mobileCatalogOpen ? 'block' : 'hidden'} mt-3 lg:mt-0 lg:block`}>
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
                        className={`grid w-full grid-cols-[38px_1fr_20px] items-center gap-2.5 border-b border-knife-lineSoft px-2.5 py-2.5 text-left transition-[background-color,border-color,box-shadow,transform] duration-150 ease-[var(--knife-ease-out)] last:border-b-0 hover:-translate-y-px motion-reduce:transition-none motion-reduce:hover:translate-y-0 ${focusRingClass} ${
                          selected
                            ? 'bg-sky-400/15 text-neutral-50 shadow-[inset_3px_0_0_rgba(125,211,252,0.8)] ring-1 ring-inset ring-sky-300/35'
                            : 'text-neutral-300 hover:bg-knife-control hover:shadow-[inset_3px_0_0_rgba(255,255,255,0.08)]'
                        }`}
                        onClick={() => {
                          setSelectedPluginId(plugin.id);
                          setActiveView('tools');
                          setMobileCatalogOpen(false);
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
                            <span aria-hidden="true" className={`h-2 w-2 shrink-0 rounded-full ${plugin.registered ? 'bg-sage-300' : 'bg-amber-300'}`} />
                            <span className="sr-only">{plugin.registered ? 'Enabled in Explorer' : 'Not enabled in Explorer'}</span>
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
            onClick={() => {
              setActiveView('settings');
              setMobileCatalogOpen(false);
            }}
          >
            <PlugConnected24Regular aria-hidden="true" className="h-5 w-5 text-neutral-400" />
            <span>
              <span className="block text-xs font-semibold text-neutral-200">Install or discover tools</span>
              <span className="mt-0.5 block text-xs text-neutral-500">Add local plugins from Settings.</span>
            </span>
            <Open24Regular aria-hidden="true" className="ml-auto h-4 w-4" />
          </button>
          </div>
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

          {activeView === 'tools' && !selectedPlugin && (
            <section
              role={loadError ? 'alert' : 'status'}
              className="mx-auto max-w-xl rounded-lg border border-knife-line bg-knife-panel p-5"
            >
              <h2 className="text-lg font-semibold text-neutral-50">
                {loadError ? 'Tools unavailable' : 'Loading tools...'}
              </h2>
              <p className="mt-2 text-sm leading-6 text-neutral-400">
                {loadError ?? 'Reading the local plugin catalog and runtime context.'}
              </p>
              {loadError && (
                <button className={`${secondaryButtonClass} mt-4`} onClick={() => reload().catch(appendError)}>
                  Retry loading tools
                </button>
              )}
            </section>
          )}

          <Suspense fallback={<div role="status" className="p-5 text-sm text-neutral-400">Loading view...</div>}>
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
                onRefresh={() => reload().catch(appendError)}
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
          </Suspense>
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
  const recentRows = recentRowsForPlugin(plugin, activity);
  const isImageTool = categoryForPlugin(plugin) === 'images';
  const toggleBusy = busyKey === `${plugin.id}:toggle`;
  const runBusy = busyKey === `${plugin.id}:run`;
  const statusLabel = pluginStatusLabel(plugin);
  const readinessLabel = environmentLabel(plugin);
  const pathValue = testFilePath.trim();
  const pathError = pathValue.length > 0 && !isAbsoluteWindowsPath(pathValue);
  const canRunPath = pathValue.length > 0 && !pathError;

  return (
    <div className="mx-auto max-w-6xl">
      <section className="border-b border-knife-line pb-5">
        <div className={`grid gap-4 xl:items-start ${isImageTool ? 'xl:grid-cols-[minmax(0,1fr)_360px]' : 'xl:grid-cols-[minmax(0,1fr)_auto]'}`}>
          <div className="flex min-w-0 flex-col gap-3 sm:flex-row">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl border border-knife-line bg-knife-controlStrong text-sky-100 sm:h-16 sm:w-16">
              <Icon aria-hidden="true" className="h-8 w-8 sm:h-9 sm:w-9" />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="min-w-0 text-balance break-words text-xl font-semibold tracking-tight text-neutral-50 sm:text-2xl">{plugin.name}</h2>
                <Badge className={statusTone(plugin)} icon={plugin.registered ? CheckmarkCircle24Regular : Warning24Regular}>
                  {statusLabel}
                </Badge>
                {readinessLabel !== statusLabel && (
                  <Badge className={environmentTone(plugin)} icon={CheckmarkCircle24Regular}>
                    {readinessLabel}
                  </Badge>
                )}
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
                  width={840}
                  height={480}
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
          <div className="grid gap-3 p-4 xl:grid-cols-[1fr_auto] xl:items-center">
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

          <div className="grid border-t border-knife-line xl:grid-cols-[minmax(240px,1fr)_1fr_auto]">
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
          <div className="grid gap-3 p-4 xl:grid-cols-[1fr_auto] xl:items-center">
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

          <div className="grid gap-2.5 border-t border-knife-line p-3 xl:grid-cols-[1fr_auto_auto]">
            <div>
              <input
                value={testFilePath}
                onChange={(event) => onFilePathChange(event.target.value)}
                aria-label={`File path to run with ${plugin.name}`}
                name="test-file-path"
                type="text"
                autoComplete="off"
                spellCheck={false}
                placeholder="Paste an absolute file path"
                aria-describedby="test-file-path-help"
                aria-invalid={pathError || undefined}
                className={`h-10 w-full rounded-md border bg-knife-input px-2.5 text-xs text-neutral-100 outline-none placeholder:text-neutral-500 transition-[border-color,box-shadow,background-color] duration-150 ease-[var(--knife-ease-out)] ${pathError ? 'border-rose-400/70' : 'border-knife-line focus:border-sky-300/60'} ${focusRingClass}`}
              />
              <p
                id="test-file-path-help"
                aria-live="polite"
                className={`mt-1.5 text-[11px] ${pathError ? 'text-rose-200' : 'text-neutral-500'}`}
              >
                {pathError
                  ? 'Use an absolute Windows path such as C:\\Media\\clip.mp4.'
                  : 'Absolute Windows path, for example C:\\Media\\clip.mp4.'}
              </p>
            </div>
            <button className={primaryButtonClass} disabled={!canRunPath || runBusy} onClick={onRunTool}>
              <Play24Regular aria-hidden="true" className="h-5 w-5" />
              Run
            </button>
            {canaryPlugin && (
              <button className={secondaryButtonClass} disabled={!canRunPath || busyKey === `${canaryPlugin.id}:run`} onClick={onRunCanary}>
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

          {recentRows.length > 0 ? (
            <div className="overflow-x-auto border-t border-knife-line">
              <div className="min-w-0 md:min-w-[760px]">
                <div className="hidden grid-cols-[1fr_150px_minmax(220px,1.2fr)] border-b border-knife-line px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-neutral-500 md:grid">
                  <span>File</span>
                  <span>Status</span>
                  <span>Output</span>
                </div>
                {recentRows.map((row) => (
                  <div key={`${row.file}-${row.output}`} className="grid grid-cols-1 gap-1.5 border-b border-knife-lineSoft px-3 py-3 text-xs last:border-b-0 md:grid-cols-[1fr_150px_minmax(220px,1.2fr)] md:items-center md:gap-0">
                    <span className="flex min-w-0 items-center gap-2 text-neutral-200">
                      <Document24Regular aria-hidden="true" className="h-5 w-5 shrink-0 text-neutral-500" />
                      <span className="truncate">{row.file}</span>
                    </span>
                    <span className={`flex items-center gap-2 ${row.status === 'Failed' || row.status === 'Needs review' ? 'text-rose-200' : 'text-sage-200'}`}>
                      {row.status === 'Failed' || row.status === 'Needs review' ? <Warning24Regular aria-hidden="true" className="h-4 w-4" /> : <CheckmarkCircle24Regular aria-hidden="true" className="h-4 w-4" />}
                      {row.status}
                    </span>
                    <span className="truncate font-mono text-xs text-neutral-400">{row.output}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="border-t border-knife-line px-4 py-5 text-xs text-neutral-400">
              No runs for this tool yet. Choose a file above to create the first result.
            </div>
          )}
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

export default HubDashboard;
