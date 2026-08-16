import { Table24Regular } from '@fluentui/react-icons';
import { ViewHeader } from '../components/ViewHeader';
import { secondaryButtonClass } from '../ui/styles';
import type { HubContext, PluginSummary } from '../types';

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

export default function DiagnosticsView({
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
            'pnpm run doctor:quick',
            'pnpm run doctor:frontend',
            'pnpm run doctor',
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
