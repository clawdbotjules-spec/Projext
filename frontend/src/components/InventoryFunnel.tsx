import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { InventoryItem } from "../api/client";

export default function InventoryFunnel({ items }: { items: InventoryItem[] }) {
  const buckets = {
    sourced: items.length,
    listed: items.filter((i) =>
      ["listed_ebay", "listed_marketplace", "listed_both"].includes(i.status),
    ).length,
    sold: items.filter((i) =>
      ["sold_ebay", "sold_marketplace", "sold_fba"].includes(i.status),
    ).length,
    escalated: items.filter((i) =>
      ["sent_to_fba", "listed_fba"].includes(i.status),
    ).length,
  };
  const data = Object.entries(buckets).map(([name, value]) => ({ name, value }));

  return (
    <div className="bg-white border border-slate-200 rounded-lg p-4 h-72">
      <div className="text-sm font-medium text-slate-700 mb-2">Inventory Funnel</div>
      <ResponsiveContainer width="100%" height="90%">
        <BarChart data={data} layout="vertical">
          <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
          <XAxis type="number" tick={{ fontSize: 11 }} />
          <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} width={80} />
          <Tooltip />
          <Bar dataKey="value" fill="#2563eb" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
