export function ViewHeader({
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
