import { PlugConnected24Regular } from '@fluentui/react-icons';
import { Switch } from '../components/Switch';
import { ViewHeader } from '../components/ViewHeader';
import { focusRingClass, secondaryButtonClass } from '../ui/styles';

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

export default function SettingsView({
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
        <div className="grid gap-2.5 p-4 lg:grid-cols-[1fr_auto]">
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
        <SettingRow
          description="Ask before running tools directly from the Hub."
          label="Confirm before manual runs"
          value={confirmBeforeRun}
          onChange={onConfirmBeforeRunChange}
        />
      </section>
    </div>
  );
}
