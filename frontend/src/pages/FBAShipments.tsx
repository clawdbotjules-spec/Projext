import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  createFbaShipment,
  getPrepChecklist,
  listFbaShipments,
  listInventory,
  type FBAShipment,
} from "../api/client";
import StatusBadge from "../components/StatusBadge";

interface PrepRow {
  inventory_id: string;
  title: string;
  asin?: string;
  fnsku?: string;
  quantity: number;
  prep_requirements: string[];
  label_type: string;
}

export default function FBAShipments() {
  const qc = useQueryClient();
  const shipments = useQuery({ queryKey: ["fba"], queryFn: listFbaShipments });
  const [checklistId, setChecklistId] = useState<string | null>(null);
  const checklist = useQuery({
    queryKey: ["fba-checklist", checklistId],
    queryFn: () => getPrepChecklist(checklistId!) as Promise<PrepRow[]>,
    enabled: !!checklistId,
  });

  const escalated = useQuery({
    queryKey: ["inventory-escalated"],
    queryFn: () => listInventory({ status: "sent_to_fba" }),
  });

  const create = useMutation({
    mutationFn: () => {
      const ids = (escalated.data || []).map((i) => i.id);
      return createFbaShipment(ids, `Shipment ${new Date().toLocaleDateString()}`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["fba"] }),
  });

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-semibold">FBA Shipments</h1>
        <button
          onClick={() => create.mutate()}
          disabled={(escalated.data || []).length === 0}
          className="px-3 py-1 bg-orange-600 text-white text-sm rounded hover:bg-orange-700 disabled:opacity-40"
        >
          New shipment from {(escalated.data || []).length} escalated items
        </button>
      </div>

      <div className="bg-white border border-slate-200 rounded overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-500 bg-slate-50 border-b">
            <tr>
              <th className="text-left p-2">Shipment</th>
              <th className="text-left p-2">Status</th>
              <th className="text-left p-2">Units</th>
              <th className="text-left p-2">Est. Profit</th>
              <th className="text-left p-2">Tracking</th>
              <th className="text-left p-2">Checklist</th>
            </tr>
          </thead>
          <tbody>
            {(shipments.data || []).map((s: FBAShipment) => (
              <tr key={s.id} className="border-b last:border-0">
                <td className="p-2">{s.shipment_name || s.id.slice(0, 8)}</td>
                <td className="p-2">
                  <StatusBadge status={s.status} />
                </td>
                <td className="p-2">{s.total_units ?? "—"}</td>
                <td className="p-2">
                  {s.estimated_profit != null ? `$${s.estimated_profit}` : "—"}
                </td>
                <td className="p-2 text-slate-500">
                  {s.tracking_number || "—"}
                </td>
                <td className="p-2">
                  <button
                    onClick={() => setChecklistId(s.id)}
                    className="text-brand-500 underline text-xs"
                  >
                    View prep
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {checklistId && (
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="flex justify-between mb-3">
            <div className="font-semibold">Prep Checklist</div>
            <button
              onClick={() => setChecklistId(null)}
              className="text-xs text-slate-500"
            >
              close
            </button>
          </div>
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-slate-500 border-b">
              <tr>
                <th className="text-left py-2">Item</th>
                <th className="text-left">ASIN</th>
                <th className="text-left">Qty</th>
                <th className="text-left">Prep</th>
                <th className="text-left">Label</th>
              </tr>
            </thead>
            <tbody>
              {(checklist.data || []).map((row) => (
                <tr key={row.inventory_id} className="border-b last:border-0">
                  <td className="py-2">{row.title}</td>
                  <td>{row.asin || "—"}</td>
                  <td>{row.quantity}</td>
                  <td className="text-xs">
                    <ul className="list-disc pl-4">
                      {row.prep_requirements.map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </td>
                  <td>{row.label_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
