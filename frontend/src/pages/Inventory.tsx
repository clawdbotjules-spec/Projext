import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  escalateInventory,
  listInventory,
  listOnEbay,
  logMarketplace,
  type InventoryItem,
} from "../api/client";
import StatusBadge from "../components/StatusBadge";

export default function Inventory() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("");
  const { data } = useQuery({
    queryKey: ["inventory", status],
    queryFn: () => listInventory({ status: status || undefined }),
  });

  const listEbay = useMutation({
    mutationFn: (id: string) => listOnEbay(id, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["inventory"] }),
  });
  const logMp = useMutation({
    mutationFn: ({ id, price }: { id: string; price: number }) =>
      logMarketplace(id, { list_price: price }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["inventory"] }),
  });
  const escalate = useMutation({
    mutationFn: (id: string) => escalateInventory(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["inventory"] }),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Inventory</h1>
      <div className="flex gap-3 bg-white border border-slate-200 rounded p-3 text-sm items-center">
        <label>Status</label>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="border rounded px-2 py-1"
        >
          <option value="">all</option>
          <option value="unlisted">unlisted</option>
          <option value="listed_ebay">listed_ebay</option>
          <option value="listed_marketplace">listed_marketplace</option>
          <option value="listed_both">listed_both</option>
          <option value="sold_ebay">sold_ebay</option>
          <option value="sent_to_fba">sent_to_fba</option>
          <option value="written_off">written_off</option>
        </select>
      </div>

      <div className="bg-white border border-slate-200 rounded overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-500 bg-slate-50 border-b">
            <tr>
              <th className="text-left p-2">Product</th>
              <th className="text-left p-2">Qty</th>
              <th className="text-left p-2">Purchase $</th>
              <th className="text-left p-2">Retailer</th>
              <th className="text-left p-2">Status</th>
              <th className="text-left p-2">Platform</th>
              <th className="text-left p-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {(data || []).map((i: InventoryItem) => (
              <tr key={i.id} className="border-b last:border-0">
                <td className="p-2">
                  <div className="font-medium">{i.product.title}</div>
                  <div className="text-xs text-slate-400">{i.product.brand}</div>
                </td>
                <td className="p-2">{i.quantity}</td>
                <td className="p-2">${i.purchase_price}</td>
                <td className="p-2">{i.purchase_retailer}</td>
                <td className="p-2">
                  <StatusBadge status={i.status} />
                </td>
                <td className="p-2 text-slate-500">{i.current_platform || "—"}</td>
                <td className="p-2 flex gap-1">
                  <button
                    disabled={!["unlisted", "listed_marketplace"].includes(i.status)}
                    onClick={() => listEbay.mutate(i.id)}
                    className="px-2 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-40"
                  >
                    List eBay
                  </button>
                  <button
                    disabled={!["unlisted", "listed_ebay"].includes(i.status)}
                    onClick={() => {
                      const price = Number(prompt("Marketplace price?", "0") || "0");
                      if (price > 0) logMp.mutate({ id: i.id, price });
                    }}
                    className="px-2 py-1 text-xs bg-purple-600 text-white rounded hover:bg-purple-700 disabled:opacity-40"
                  >
                    Log MP
                  </button>
                  <button
                    disabled={i.status === "sent_to_fba" || i.status === "written_off"}
                    onClick={() => escalate.mutate(i.id)}
                    className="px-2 py-1 text-xs bg-orange-600 text-white rounded hover:bg-orange-700 disabled:opacity-40"
                  >
                    → FBA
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
