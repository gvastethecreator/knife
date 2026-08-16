import { focusRingClass } from '../ui/styles';

export function Switch({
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
