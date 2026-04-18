import clsx from "clsx";

const STYLES: Record<string, string> = {
  unlisted: "bg-slate-200 text-slate-700",
  listed_ebay: "bg-blue-100 text-blue-700",
  listed_marketplace: "bg-purple-100 text-purple-700",
  listed_both: "bg-teal-100 text-teal-700",
  sold_ebay: "bg-emerald-100 text-emerald-700",
  sold_marketplace: "bg-emerald-100 text-emerald-700",
  sold_fba: "bg-emerald-100 text-emerald-700",
  sold: "bg-emerald-100 text-emerald-700",
  sent_to_fba: "bg-orange-100 text-orange-700",
  listed_fba: "bg-amber-100 text-amber-700",
  returned: "bg-yellow-100 text-yellow-700",
  written_off: "bg-rose-100 text-rose-700",
  active: "bg-blue-100 text-blue-700",
  ended: "bg-slate-200 text-slate-700",
  escalated: "bg-orange-100 text-orange-700",
  cancelled: "bg-rose-100 text-rose-700",
  new: "bg-yellow-100 text-yellow-700",
  purchased: "bg-emerald-100 text-emerald-700",
  skipped: "bg-slate-200 text-slate-700",
  expired: "bg-rose-100 text-rose-700",
};

export default function StatusBadge({ status }: { status: string }) {
  return (
    <span
      className={clsx(
        "inline-flex items-center px-2 py-0.5 rounded text-xs font-medium",
        STYLES[status] || "bg-slate-200 text-slate-700",
      )}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}
