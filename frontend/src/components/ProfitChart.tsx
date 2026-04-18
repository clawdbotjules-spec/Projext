import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ProfitPoint } from "../api/client";

export default function ProfitChart({ data }: { data: ProfitPoint[] }) {
  return (
    <div className="bg-white border border-slate-200 rounded-lg p-4 h-72">
      <div className="text-sm font-medium text-slate-700 mb-2">Profit (last 30d)</div>
      <ResponsiveContainer width="100%" height="90%">
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
          <YAxis tick={{ fontSize: 11 }} />
          <Tooltip formatter={(v: number) => `$${v.toFixed(2)}`} />
          <Line
            type="monotone"
            dataKey="profit"
            stroke="#2563eb"
            strokeWidth={2}
            dot={false}
          />
          <Line
            type="monotone"
            dataKey="revenue"
            stroke="#10b981"
            strokeWidth={1}
            dot={false}
            strokeDasharray="4 4"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
