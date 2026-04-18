import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  listDeals,
  purchaseDeal,
  scanRetailer,
  skipDeal,
  type Deal,
} from "../api/client";
import StatusBadge from "../components/StatusBadge";

const RETAILERS = ["walmart", "target", "home_depot", "cvs", "walgreens"];

export default function Deals() {
  const qc = useQueryClient();
  const [status, setStatus] = useState<string>("new");
  const [retailer, setRetailer] = useState<string>("");
  const [minDiscount, setMinDiscount] = useState<number>(30);

  const { data } = useQuery({
    queryKey: ["deals", status, retailer, minDiscount],
    queryFn: () =>
      listDeals({
        status: status || undefined,
        retailer: retailer || undefined,
        min_discount: minDiscount || undefined,
      }),
  });

  const purchase = useMutation({
    mutationFn: ({ id, qty, price }: { id: string; qty: number; price: number }) =>
      purchaseDeal(id, { quantity: qty, actual_price_paid: price }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["deals"] }),
  });
  const skip = useMutation({
    mutationFn: (id: string) => skipDeal(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["deals"] }),
  });
  const scan = useMutation({
    mutationFn: (r: string) => scanRetailer(r),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["deals"] }),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Deals</h1>
        <div className="flex gap-2">
          {RETAILERS.map((r) => (
            <button
              key={r}
              onClick={() => scan.mutate(r)}
              className="px-3 py-1 text-xs bg-slate-800 text-white rounded hover:bg-slate-700"
            >
              Scan {r}
            </button>
          ))}
        </div>
      </div>

      <div className="flex gap-3 bg-white border border-slate-200 rounded p-3 items-center text-sm">
        <label>Status</label>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="border rounded px-2 py-1"
        >
          <option value="">all</option>
          <option value="new">new</option>
          <option value="purchased">purchased</option>
          <option value="skipped">skipped</option>
          <option value="expired">expired</option>
        </select>
        <label>Retailer</label>
        <select
          value={retailer}
          onChange={(e) => setRetailer(e.target.value)}
          className="border rounded px-2 py-1"
        >
          <option value="">all</option>
          {RETAILERS.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
        <label>Min discount %</label>
        <input
          type="number"
          value={minDiscount}
          onChange={(e) => setMinDiscount(Number(e.target.value) || 0)}
          className="border rounded px-2 py-1 w-20"
        />
      </div>

      <div className="bg-white border border-slate-200 rounded overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500 uppercase border-b bg-slate-50">
            <tr>
              <th className="text-left p-2">Product</th>
              <th className="text-left p-2">Retailer</th>
              <th className="text-left p-2">Clearance</th>
              <th className="text-left p-2">Was</th>
              <th className="text-left p-2">Discount</th>
              <th className="text-left p-2">Status</th>
              <th className="text-left p-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {(data || []).map((d: Deal) => (
              <tr key={d.id} className="border-b last:border-0">
                <td className="p-2">
                  <a
                    href={d.retailer_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-brand-500 hover:underline"
                  >
                    {d.product.title}
                  </a>
                  <div className="text-xs text-slate-400">{d.product.brand}</div>
                </td>
                <td className="p-2">{d.retailer}</td>
                <td className="p-2 font-semibold">${d.clearance_price}</td>
                <td className="p-2 line-through text-slate-400">${d.original_price}</td>
                <td className="p-2 text-emerald-600 font-medium">
                  {d.discount_pct.toFixed(0)}%
                </td>
                <td className="p-2">
                  <StatusBadge status={d.status} />
                </td>
                <td className="p-2 flex gap-1">
                  <button
                    disabled={d.status !== "new"}
                    onClick={() =>
                      purchase.mutate({ id: d.id, qty: 1, price: d.clearance_price })
                    }
                    className="px-2 py-1 bg-emerald-600 text-white text-xs rounded hover:bg-emerald-700 disabled:opacity-40"
                  >
                    Buy
                  </button>
                  <button
                    disabled={d.status !== "new"}
                    onClick={() => skip.mutate(d.id)}
                    className="px-2 py-1 bg-slate-200 text-slate-700 text-xs rounded hover:bg-slate-300 disabled:opacity-40"
                  >
                    Skip
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
