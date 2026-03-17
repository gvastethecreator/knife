import { useEffect, useMemo, useState } from 'react';
import { listen } from '@tauri-apps/api/event';
import { getCurrentWebviewWindow } from '@tauri-apps/api/webviewWindow';
import {
    isPermissionGranted,
    requestPermission,
    sendNotification,
} from '@tauri-apps/plugin-notification';
import {
    closeOverlay,
    getHubContext,
    installPlugin,
    launchPluginGui,
    listInstalledPlugins,
    registerPlugin,
    uninstallPlugin,
    unregisterPlugin,
} from './lib/api';
import type { HubContext, OperationResult, OverlayPayload, PluginSummary } from './types';

const buttonClass =
    'rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm font-medium text-slate-100 transition hover:border-emerald-400/60 hover:bg-emerald-400/10 disabled:cursor-not-allowed disabled:opacity-50';

const overlayWindowLabel = 'overlay';

async function notifyOverlayResult(payload: OverlayPayload) {
    let granted = await isPermissionGranted();
    if (!granted) {
        granted = (await requestPermission()) === 'granted';
    }

    if (!granted) return;

    const body = payload.outputPath
        ? `Salida: ${payload.outputPath}`
        : payload.detail ?? payload.filePath;

    sendNotification({
        title: payload.phase === 'success' ? 'Knife terminó una tarea' : 'Knife encontró un error',
        body,
    });
}

function HubDashboard() {
    const [plugins, setPlugins] = useState<PluginSummary[]>([]);
    const [hubContext, setHubContext] = useState<HubContext | null>(null);
    const [installPath, setInstallPath] = useState('');
    const [busyKey, setBusyKey] = useState<string | null>(null);
    const [activityLog, setActivityLog] = useState<string[]>([]);
    const [filter, setFilter] = useState('');

    const visiblePlugins = useMemo(() => {
        const term = filter.trim().toLowerCase();
        if (!term) return plugins;
        return plugins.filter((plugin) => {
            return [plugin.id, plugin.name, plugin.description ?? ''].some((value) =>
                value.toLowerCase().includes(term),
            );
        });
    }, [plugins, filter]);

    const appendLog = (result: OperationResult) => {
        setActivityLog((current) => [
            `[${new Date().toLocaleTimeString()}] ${result.title}: ${result.message}`,
            ...result.details.map((detail) => `  • ${detail}`),
            ...current,
        ]);
    };

    const reload = async () => {
        const [pluginList, context] = await Promise.all([listInstalledPlugins(), getHubContext()]);
        setPlugins(pluginList);
        setHubContext(context);
    };

    useEffect(() => {
        reload().catch((error) => {
            setActivityLog((current) => [`[BOOT] Error cargando plugins: ${String(error)}`, ...current]);
        });
    }, []);

    const runAction = async (busy: string, action: () => Promise<OperationResult>) => {
        setBusyKey(busy);
        try {
            const result = await action();
            appendLog(result);
            await reload();
        } catch (error) {
            setActivityLog((current) => [`[ERROR] ${String(error)}`, ...current]);
        } finally {
            setBusyKey(null);
        }
    };

    return (
        <div className="min-h-screen text-slate-100">
            <div className="mx-auto flex max-w-7xl flex-col gap-6 px-6 py-8">
                <header className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 shadow-glow backdrop-blur">
                    <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
                        <div>
                            <p className="text-sm font-semibold uppercase tracking-[0.2em] text-emerald-300">
                                Knife Hub
                            </p>
                            <h1 className="mt-2 text-4xl font-semibold">Arsenal de plugins, sin carpetas ocultas</h1>
                            <p className="mt-3 max-w-3xl text-sm text-slate-300">
                                Gestiona plugins, registra el menú contextual y lanza interfaces gráficas desde un único panel.
                            </p>
                        </div>

                        <div className="grid gap-3 text-sm text-slate-300 sm:grid-cols-3">
                            <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                                <div className="text-xs uppercase tracking-widest text-slate-400">Plugins root</div>
                                <div className="mt-2 break-all text-slate-100">{hubContext?.pluginsRoot ?? '...'}</div>
                            </div>
                            <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                                <div className="text-xs uppercase tracking-widest text-slate-400">CLI bridge</div>
                                <div className="mt-2 break-all text-slate-100">{hubContext?.cliPath ?? '...'}</div>
                            </div>
                            <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                                <div className="text-xs uppercase tracking-widest text-slate-400">Plugins detectados</div>
                                <div className="mt-2 text-2xl font-semibold text-emerald-300">{hubContext?.pluginCount ?? 0}</div>
                            </div>
                        </div>
                    </div>
                </header>

                <section className="grid gap-6 xl:grid-cols-[2fr,1fr]">
                    <div className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 shadow-glow backdrop-blur">
                        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                            <div>
                                <h2 className="text-2xl font-semibold">Plugins instalados</h2>
                                <p className="text-sm text-slate-400">
                                    Instala desde carpeta o `.zip`, lanza GUIs y sincroniza registro de Windows.
                                </p>
                            </div>
                            <div className="flex gap-3">
                                <input
                                    value={filter}
                                    onChange={(event) => setFilter(event.target.value)}
                                    placeholder="Buscar plugin..."
                                    className="rounded-xl border border-white/10 bg-black/20 px-4 py-2 text-sm outline-none ring-0 placeholder:text-slate-500 focus:border-emerald-400/60"
                                />
                                <button className={buttonClass} onClick={() => reload()}>
                                    Refrescar
                                </button>
                            </div>
                        </div>

                        <div className="mt-6 flex flex-col gap-3 rounded-2xl border border-dashed border-white/10 bg-black/10 p-4">
                            <label className="text-sm font-medium text-slate-300">Instalar plugin local</label>
                            <div className="flex flex-col gap-3 lg:flex-row">
                                <input
                                    value={installPath}
                                    onChange={(event) => setInstallPath(event.target.value)}
                                    placeholder="Ruta a carpeta o ZIP del plugin"
                                    className="flex-1 rounded-xl border border-white/10 bg-slate-950/80 px-4 py-3 text-sm outline-none placeholder:text-slate-500 focus:border-emerald-400/60"
                                />
                                <button
                                    className={buttonClass}
                                    disabled={!installPath.trim() || busyKey === 'install'}
                                    onClick={() =>
                                        runAction('install', async () => {
                                            const result = await installPlugin(installPath.trim());
                                            setInstallPath('');
                                            return result;
                                        })
                                    }
                                >
                                    Instalar
                                </button>
                            </div>
                        </div>

                        <div className="mt-6 grid gap-4 lg:grid-cols-2">
                            {visiblePlugins.map((plugin) => (
                                <article
                                    key={plugin.id}
                                    className="rounded-2xl border border-white/10 bg-white/[0.03] p-5 shadow-glow"
                                >
                                    <div className="flex items-start justify-between gap-3">
                                        <div>
                                            <h3 className="text-lg font-semibold">{plugin.name}</h3>
                                            <p className="mt-1 text-xs uppercase tracking-[0.2em] text-emerald-300">{plugin.id}</p>
                                        </div>
                                        <span className="rounded-full border border-white/10 bg-black/20 px-3 py-1 text-xs text-slate-300">
                                            {plugin.environmentType}
                                        </span>
                                    </div>

                                    <p className="mt-4 min-h-[3rem] text-sm text-slate-300">
                                        {plugin.description || 'Sin descripción. A veces el manifiesto viene zen.'}
                                    </p>

                                    <div className="mt-4 flex flex-wrap gap-2">
                                        {plugin.targets.map((target) => (
                                            <span
                                                key={`${plugin.id}-${target}`}
                                                className="rounded-full border border-white/10 bg-black/20 px-2.5 py-1 text-xs text-slate-400"
                                            >
                                                {target}
                                            </span>
                                        ))}
                                    </div>

                                    <div className="mt-4 rounded-xl border border-white/10 bg-black/20 p-3 text-xs text-slate-400">
                                        <div className="font-medium text-slate-300">Ruta</div>
                                        <div className="mt-1 break-all">{plugin.path}</div>
                                    </div>

                                    <div className="mt-5 flex flex-wrap gap-2">
                                        <button
                                            className={buttonClass}
                                            disabled={busyKey === `${plugin.id}:register`}
                                            onClick={() => runAction(`${plugin.id}:register`, () => registerPlugin(plugin.id))}
                                        >
                                            Registrar menú
                                        </button>
                                        <button
                                            className={buttonClass}
                                            disabled={busyKey === `${plugin.id}:unregister`}
                                            onClick={() => runAction(`${plugin.id}:unregister`, () => unregisterPlugin(plugin.id))}
                                        >
                                            Quitar menú
                                        </button>
                                        <button
                                            className={buttonClass}
                                            disabled={!plugin.hasGui || busyKey === `${plugin.id}:launch`}
                                            onClick={() => runAction(`${plugin.id}:launch`, () => launchPluginGui(plugin.id))}
                                        >
                                            Abrir GUI
                                        </button>
                                        <button
                                            className={`${buttonClass} border-rose-500/20 text-rose-100 hover:border-rose-400/60 hover:bg-rose-500/10`}
                                            disabled={busyKey === `${plugin.id}:uninstall`}
                                            onClick={() => runAction(`${plugin.id}:uninstall`, () => uninstallPlugin(plugin.id))}
                                        >
                                            Desinstalar
                                        </button>
                                    </div>
                                </article>
                            ))}
                        </div>
                    </div>

                    <aside className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 shadow-glow backdrop-blur">
                        <h2 className="text-2xl font-semibold">Actividad</h2>
                        <p className="mt-2 text-sm text-slate-400">
                            Log local de instalación y operaciones del Hub. No es streaming mágico todavía, pero ya evita la caja negra silenciosa.
                        </p>

                        <div className="mt-6 rounded-2xl border border-white/10 bg-black/30 p-4">
                            <pre className="max-h-[60vh] overflow-auto whitespace-pre-wrap text-xs leading-6 text-slate-300">
                                {activityLog.length > 0
                                    ? activityLog.join('\n')
                                    : 'Aquí aparecerán las acciones del Hub: instalaciones, lanzamientos, registro y limpiezas.'}
                            </pre>
                        </div>
                    </aside>
                </section>
            </div>
        </div>
    );
}

function OverlayToast() {
    const [payload, setPayload] = useState<OverlayPayload>({
        phase: 'starting',
        pluginId: 'knife',
        filePath: '',
        progress: 5,
        status: 'Preparando ejecución…',
        detail: 'Conectando el overlay con el runner del plugin.',
        outputPath: null,
    });

    useEffect(() => {
        let cancelled = false;
        let timeout: number | undefined;
        const unlisten = listen<OverlayPayload>('knife://overlay', (event) => {
            if (!cancelled) {
                setPayload(event.payload);
            }
        });

        return () => {
            cancelled = true;
            if (timeout) window.clearTimeout(timeout);
            unlisten.then((dispose) => dispose());
        };
    }, []);

    useEffect(() => {
        if (payload.phase !== 'success' && payload.phase !== 'error') return;

        notifyOverlayResult(payload).catch(() => {
            // Si la notificación falla, no rompemos el overlay. Drama mínimo.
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
    const barClass = isError ? 'bg-rose-400' : 'bg-emerald-400';

    return (
        <div className="flex min-h-screen items-end justify-end bg-transparent p-4 text-slate-100">
            <div className="w-[420px] rounded-[28px] border border-white/15 bg-slate-950/85 p-4 shadow-2xl backdrop-blur-2xl">
                <div className="flex items-start gap-3">
                    <div
                        className={`mt-1 flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl ${isError ? 'bg-rose-500/20 text-rose-200' : 'bg-emerald-500/20 text-emerald-200'
                            }`}
                    >
                        {isError ? '!' : isDone ? '✓' : '⋯'}
                    </div>

                    <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-3">
                            <p className="truncate text-sm font-semibold uppercase tracking-[0.2em] text-slate-400">
                                Knife ejecutando
                            </p>
                            <span className="text-sm font-semibold text-slate-200">{Math.min(payload.progress, 100)}%</span>
                        </div>

                        <h2 className="mt-1 truncate text-lg font-semibold text-slate-50">{payload.status}</h2>
                        <p className="mt-1 line-clamp-2 text-sm text-slate-300">
                            {payload.detail || payload.outputPath || payload.filePath || 'Esperando salida del plugin…'}
                        </p>

                        <div className="mt-4 h-2 overflow-hidden rounded-full bg-white/10">
                            <div
                                className={`h-full rounded-full transition-all duration-300 ${barClass}`}
                                style={{ width: `${Math.min(payload.progress, 100)}%` }}
                            />
                        </div>

                        <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
                            <span className="truncate">{payload.pluginId}</span>
                            <span>{isError ? 'Revisa el detalle en la notificación' : isDone ? 'Cerrando…' : 'Procesando…'}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

function App() {
    const windowLabel = useMemo(() => getCurrentWebviewWindow().label, []);

    if (windowLabel === overlayWindowLabel) {
        return <OverlayToast />;
    }

    return <HubDashboard />;
}

export default App;
