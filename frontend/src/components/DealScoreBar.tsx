import clsx from "clsx";

export default function DealScoreBar({ score }: { score: number }) {
  const color =
    score >= 70 ? "bg-emerald-500" : score >= 50 ? "bg-amber-500" : "bg-rose-500";
  return (
    <div className="flex items-center gap-2 min-w-[100px]">
      <div className="h-2 bg-slate-200 rounded w-16 overflow-hidden">
        <div className={clsx("h-full", color)} style={{ width: `${score}%` }} />
      </div>
      <span className="text-xs font-medium text-slate-700">{score}</span>
    </div>
  );
}
