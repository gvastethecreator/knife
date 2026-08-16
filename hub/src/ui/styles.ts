export const focusRingClass =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-300/70 focus-visible:ring-offset-2 focus-visible:ring-offset-knife-bg';
export const buttonBase =
  `inline-flex min-h-9 items-center justify-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition-[background-color,border-color,color,box-shadow,transform] duration-150 ease-[var(--knife-ease-out)] active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-45 disabled:active:scale-100 motion-reduce:transition-none motion-reduce:active:scale-100 ${focusRingClass}`;
export const primaryButtonClass =
  `${buttonBase} bg-sage-400 text-neutral-950 hover:bg-sage-300`;
export const secondaryButtonClass =
  `${buttonBase} border border-knife-line bg-knife-controlStrong text-neutral-100 hover:border-knife-lineStrong hover:bg-knife-controlHover`;
export const dangerButtonClass =
  `${buttonBase} border border-rose-400/25 bg-rose-500/10 text-rose-200 hover:border-rose-300/50 hover:bg-rose-500/15`;
export const ghostButtonClass =
  `${buttonBase} text-neutral-300 hover:bg-knife-controlStrong hover:text-neutral-50`;
