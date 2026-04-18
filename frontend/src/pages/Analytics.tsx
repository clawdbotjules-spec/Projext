import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  getCategoryMetrics,
  getPlatformMetrics,
  getROIDistribution,
} from "../api/client";

const COLORS = ["#2563eb", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899"];

export default function Analytics() {
  const platform = useQuery({ queryKey: ["pl-metric"], queryFn: getPlatformMetrics });
  const category = useQuery({ queryKey: ["cat-metric"], queryFn: getCategoryMetrics });
  const roi = useQuery({ queryKey: ["roi-metric"], queryFn: getROIDistribution });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Analytics</h1>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded p-4 h-80">
          <div className="text-sm font-medium mb-2">Profit by Platform</div>
          <ResponsiveContainer width="100%" height="90%">
            <PieChart>
              <Pie
                data={platform.data || []}
                dataKey="profit"
                nameKey="platform"
                cx="50%"
                cy="50%"
                outerRadius={100}
                label
              >
                {(platform.data || []).map((_: unknown, i: number) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Legend />
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-slate-200 rounded p-4 h-80">
          <div className="text-sm font-medium mb-2">Profit by Category</div>
          <ResponsiveContainer width="100%" height="90%">
            <BarChart data={category.data || []}>
              <XAxis dataKey="category" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="profit" fill="#2563eb" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-slate-200 rounded p-4 h-80 md:col-span-2">
          <div className="text-sm font-medium mb-2">ROI Distribution</div>
          <ResponsiveContainer width="100%" height="90%">
            <BarChart data={roi.data || []}>
              <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#10b981" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
