import { Beaker24Regular } from '@fluentui/react-icons';
import { ViewHeader } from '../components/ViewHeader';
import type { ActivityItem } from '../domain/activity';
import { focusRingClass, secondaryButtonClass } from '../ui/styles';
import type { PluginSummary } from '../types';

export default function RunsView({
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
        <div className="grid gap-2.5 p-3 lg:grid-cols-[1fr_auto]">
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
          <div className="hidden grid-cols-[150px_1fr_120px] border-b border-knife-line px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-neutral-500 md:grid">
            <span>Time</span>
            <span>Event</span>
            <span>Status</span>
          </div>
          {activity.length > 0 ? (
            activity.map((item) => (
              <div key={item.id} className="grid grid-cols-1 gap-1.5 border-b border-knife-lineSoft px-3 py-3 text-xs last:border-b-0 md:grid-cols-[150px_1fr_120px] md:gap-3">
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
            <div className="p-5 text-xs text-neutral-400">No activity in this session yet.</div>
          )}
        </div>
      </section>
    </div>
  );
}
