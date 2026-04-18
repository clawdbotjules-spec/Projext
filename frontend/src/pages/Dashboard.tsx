import { useQuery } from "@tanstack/react-query";
import {
  getProfitSeries,
  getSummary,
  listInventory,
  listListings,
} from "../api/client";
import MetricCard from "../components/MetricCard";
import ProfitChart from "../components/ProfitChart";
import InventoryFunnel from "../components/InventoryFunnel";
import StatusBadge from "../components/StatusBadge";

const fmtMoney = (n: number) =>
  n.toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });

export default function Dashboard() {
  const summary = useQuery({ queryKey: ["summary"], queryFn: getSummary });
  const profit = useQuery({ queryKey: ["profit"], queryFn: () => getProfitSeries() });
  const inventory = useQuery({ queryKey: ["inventory-sm"], queryFn: () => listInventory({ limit: 500 }) });
  const recentListings = useQuery({ queryKey: ["listings-sm"], queryFn: () => listListings({ limit: 10 }) });

  const s = summary.data;
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Dashboard</h1>
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard
          title="Inventory Value"
          value={s ? fmtMoney(s.total_inventory_value) : "…"}
        />
        <MetricCard
          title="Expected Revenue"
          value={s ? fmtMoney(s.total_expected_revenue) : "…"}
        />
        <MetricCard title="Active Listings" value={s?.items_listed ?? "…"} />
        <MetricCard
          title="Sold (week)"
          value={s?.items_sold_week ?? "…"}
          subtitle={s ? `${s.items_sold_month} in 30d` : undefined}
        />
        <MetricCard
          title="Profit (week)"
          value={s ? fmtMoney(s.profit_week) : "…"}
          subtitle={s ? `Month: ${fmtMoney(s.profit_month)}` : undefined}
          trend={s && s.profit_week >= 0 ? "up" : "down"}
        />
        <MetricCard
          title="Avg ROI"
          value={s ? `${s.average_roi.toFixed(1)}%` : "…"}
          subtitle={
            s
              ? `eBay ${s.sell_through_ebay}% • MP ${s.sell_through_marketplace}% • FBA ${s.sell_through_fba}%`
              : undefined
          }
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <ProfitChart data={profit.data || []} />
        <InventoryFunnel items={inventory.data || []} />
      </div>

      <section className="bg-white border border-slate-200 rounded-lg p-4">
        <div className="text-sm font-medium text-slate-700 mb-3">Recent Listings</div>
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500 uppercase border-b">
            <tr>
              <th className="text-left py-2">Listed</th>
              <th className="text-left">Platform</th>
              <th className="text-left">Price</th>
              <th className="text-left">Status</th>
              <th className="text-left">Watchers / Views</th>
            </tr>
          </thead>
          <tbody>
            {(recentListings.data || []).map((l) => (
              <tr key={l.id} className="border-b last:border-0">
                <td className="py-2">{new Date(l.listed_at).toLocaleDateString()}</td>
                <td>{l.platform}</td>
                <td>${l.list_price}</td>
                <td>
                  <StatusBadge status={l.status} />
                </td>
                <td>
                  {l.watchers} / {l.views}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
