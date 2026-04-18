import clsx from "clsx";

interface Props {
  sellByDate?: string | null;
}

export default function CountdownTimer({ sellByDate }: Props) {
  if (!sellByDate) return <span className="text-slate-400 text-xs">—</span>;
  const target = new Date(sellByDate).getTime();
  const now = Date.now();
  const msLeft = target - now;
  const daysLeft = Math.ceil(msLeft / (1000 * 60 * 60 * 24));

  let color = "bg-emerald-500";
  if (daysLeft <= 1) color = "bg-rose-500";
  else if (daysLeft <= 3) color = "bg-orange-500";
  else if (daysLeft <= 7) color = "bg-amber-500";

  const pctLeft = Math.max(0, Math.min(100, (daysLeft / 14) * 100));
  return (
    <div className="flex items-center gap-2 min-w-[120px]">
      <div className="h-2 bg-slate-200 rounded w-20 overflow-hidden">
        <div className={clsx("h-full", color)} style={{ width: `${pctLeft}%` }} />
      </div>
      <span className="text-xs text-slate-600 font-medium">
        {daysLeft > 0 ? `${daysLeft}d` : "Due"}
      </span>
    </div>
  );
}
