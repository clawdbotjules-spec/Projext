import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, getSettings, updateSetting } from "../api/client";

interface SettingsShape {
  min_roi_threshold: number;
  min_profit_per_unit: number;
  max_sales_rank: number;
  ebay_sell_window_days: number;
  auto_price_drop_day: number;
  price_drop_percentage: number;
  enabled_retailers: string[];
  telegram_enabled: boolean;
  [key: string]: unknown;
}

const RETAILERS = ["walmart", "target", "home_depot", "cvs", "walgreens"];

export default function Settings() {
  const qc = useQueryClient();
  const { data } = useQuery<SettingsShape>({
    queryKey: ["settings"],
    queryFn: () => getSettings() as Promise<SettingsShape>,
  });
  const [draft, setDraft] = useState<Partial<SettingsShape>>({});

  useEffect(() => {
    if (data && Object.keys(draft).length === 0) setDraft(data);
  }, [data]);

  const save = useMutation({
    mutationFn: async () => {
      for (const [key, value] of Object.entries(draft)) {
        await updateSetting(key, value as unknown);
      }
      return true;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["settings"] }),
  });

  const test = async (endpoint: string) => {
    try {
      const r = await api.post(endpoint);
      alert(`OK: ${JSON.stringify(r.data)}`);
    } catch (err: unknown) {
      const e = err as { response?: { data?: { detail?: string } } };
      alert(`Error: ${e.response?.data?.detail || "unknown"}`);
    }
  };

  if (!data) return <div>Loading…</div>;

  const update = <K extends keyof SettingsShape>(key: K, value: SettingsShape[K]) =>
    setDraft((d) => ({ ...d, [key]: value }));

  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-2xl font-semibold">Settings</h1>

      <section className="bg-white border rounded p-4 space-y-3">
        <div className="font-medium">Deal thresholds</div>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <label>
            Min ROI (%)
            <input
              type="number"
              value={draft.min_roi_threshold as number ?? 0}
              onChange={(e) => update("min_roi_threshold", Number(e.target.value))}
              className="mt-1 w-full border rounded px-2 py-1"
            />
          </label>
          <label>
            Min profit per unit ($)
            <input
              type="number"
              value={draft.min_profit_per_unit as number ?? 0}
              onChange={(e) => update("min_profit_per_unit", Number(e.target.value))}
              className="mt-1 w-full border rounded px-2 py-1"
            />
          </label>
          <label>
            Max sales rank
            <input
              type="number"
              value={draft.max_sales_rank as number ?? 0}
              onChange={(e) => update("max_sales_rank", Number(e.target.value))}
              className="mt-1 w-full border rounded px-2 py-1"
            />
          </label>
          <label>
            eBay sell window (days)
            <input
              type="number"
              value={draft.ebay_sell_window_days as number ?? 14}
              onChange={(e) => update("ebay_sell_window_days", Number(e.target.value))}
              className="mt-1 w-full border rounded px-2 py-1"
            />
          </label>
          <label>
            Price drop day
            <input
              type="number"
              value={draft.auto_price_drop_day as number ?? 10}
              onChange={(e) => update("auto_price_drop_day", Number(e.target.value))}
              className="mt-1 w-full border rounded px-2 py-1"
            />
          </label>
          <label>
            Price drop %
            <input
              type="number"
              value={draft.price_drop_percentage as number ?? 15}
              onChange={(e) => update("price_drop_percentage", Number(e.target.value))}
              className="mt-1 w-full border rounded px-2 py-1"
            />
          </label>
        </div>
      </section>

      <section className="bg-white border rounded p-4 space-y-3">
        <div className="font-medium">Enabled retailers</div>
        <div className="flex gap-3">
          {RETAILERS.map((r) => {
            const checked = ((draft.enabled_retailers as string[]) || []).includes(r);
            return (
              <label key={r} className="flex items-center gap-1 text-sm">
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={(e) => {
                    const current = (draft.enabled_retailers as string[]) || [];
                    const next = e.target.checked
                      ? [...current, r]
                      : current.filter((x) => x !== r);
                    update("enabled_retailers", next);
                  }}
                />
                {r}
              </label>
            );
          })}
        </div>
      </section>

      <section className="bg-white border rounded p-4 space-y-3">
        <div className="font-medium">Test connections</div>
        <div className="flex gap-2">
          <button
            onClick={() => test("/api/settings/test-keepa")}
            className="px-3 py-1 bg-slate-700 text-white text-sm rounded"
          >
            Test Keepa
          </button>
          <button
            onClick={() => test("/api/settings/test-ebay")}
            className="px-3 py-1 bg-slate-700 text-white text-sm rounded"
          >
            Test eBay
          </button>
          <button
            onClick={() => test("/api/settings/test-telegram")}
            className="px-3 py-1 bg-slate-700 text-white text-sm rounded"
          >
            Test Telegram
          </button>
        </div>
      </section>

      <button
        onClick={() => save.mutate()}
        className="px-4 py-2 bg-brand-500 text-white rounded hover:bg-brand-600"
      >
        Save settings
      </button>
    </div>
  );
}
