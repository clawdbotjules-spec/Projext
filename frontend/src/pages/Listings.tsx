import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  endListing,
  listListings,
  updateListingPrice,
  type Listing,
} from "../api/client";
import CountdownTimer from "../components/CountdownTimer";
import StatusBadge from "../components/StatusBadge";

const PLATFORM_ICON: Record<string, string> = {
  ebay: "🟦",
  marketplace: "🟣",
  amazon_fba: "🟧",
};

export default function Listings() {
  const qc = useQueryClient();
  const [platform, setPlatform] = useState("");
  const [status, setStatus] = useState("active");
  const { data } = useQuery({
    queryKey: ["listings", platform, status],
    queryFn: () =>
      listListings({
        platform: platform || undefined,
        status: status || undefined,
      }),
  });

  const drop = useMutation({
    mutationFn: ({ id, price }: { id: string; price: number }) =>
      updateListingPrice(id, price),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["listings"] }),
  });
  const end = useMutation({
    mutationFn: (id: string) => endListing(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["listings"] }),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Listings</h1>

      <div className="flex gap-3 bg-white border border-slate-200 rounded p-3 text-sm items-center">
        <label>Platform</label>
        <select
          value={platform}
          onChange={(e) => setPlatform(e.target.value)}
          className="border rounded px-2 py-1"
        >
          <option value="">all</option>
          <option value="ebay">eBay</option>
          <option value="marketplace">Marketplace</option>
          <option value="amazon_fba">Amazon FBA</option>
        </select>
        <label>Status</label>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="border rounded px-2 py-1"
        >
          <option value="">all</option>
          <option value="active">active</option>
          <option value="sold">sold</option>
          <option value="ended">ended</option>
          <option value="escalated">escalated</option>
        </select>
      </div>

      <div className="bg-white border border-slate-200 rounded overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-500 bg-slate-50 border-b">
            <tr>
              <th className="text-left p-2">Platform</th>
              <th className="text-left p-2">Listed</th>
              <th className="text-left p-2">Price</th>
              <th className="text-left p-2">Views / W</th>
              <th className="text-left p-2">Drops</th>
              <th className="text-left p-2">Status</th>
              <th className="text-left p-2">Time Left</th>
              <th className="text-left p-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {(data || []).map((l: Listing) => (
              <tr key={l.id} className="border-b last:border-0">
                <td className="p-2">
                  {PLATFORM_ICON[l.platform]} {l.platform}
                </td>
                <td className="p-2">
                  {new Date(l.listed_at).toLocaleDateString()}
                </td>
                <td className="p-2 font-medium">${l.list_price}</td>
                <td className="p-2">
                  {l.views} / {l.watchers}
                </td>
                <td className="p-2">{l.price_drops}</td>
                <td className="p-2">
                  <StatusBadge status={l.status} />
                </td>
                <td className="p-2">
                  <CountdownTimer sellByDate={l.sell_by_date} />
                </td>
                <td className="p-2 flex gap-1">
                  <button
                    disabled={l.status !== "active"}
                    onClick={() => {
                      const next = Number(
                        prompt("New price?", String(l.list_price)) || "0",
                      );
                      if (next > 0) drop.mutate({ id: l.id, price: next });
                    }}
                    className="px-2 py-1 text-xs bg-amber-500 text-white rounded hover:bg-amber-600 disabled:opacity-40"
                  >
                    Drop Price
                  </button>
                  <button
                    disabled={l.status !== "active"}
                    onClick={() => end.mutate(l.id)}
                    className="px-2 py-1 text-xs bg-slate-700 text-white rounded hover:bg-slate-800 disabled:opacity-40"
                  >
                    End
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
