interface Props {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: "up" | "down" | "flat";
}

export default function MetricCard({ title, value, subtitle, trend }: Props) {
  const trendColor =
    trend === "up" ? "text-emerald-600" : trend === "down" ? "text-rose-600" : "text-slate-400";
  return (
    <div className="rounded-lg bg-white shadow-sm border border-slate-200 p-4">
      <div className="text-xs uppercase tracking-wide text-slate-500">{title}</div>
      <div className="mt-2 text-2xl font-semibold text-slate-900">{value}</div>
      {subtitle && (
        <div className={`mt-1 text-xs ${trendColor}`}>{subtitle}</div>
      )}
    </div>
  );
}
