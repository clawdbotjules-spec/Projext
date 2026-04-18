import { useQuery } from "@tanstack/react-query";
import { getProfitSeries, getSummary } from "../api/client";

export function useSummary() {
  return useQuery({ queryKey: ["summary"], queryFn: getSummary });
}

export function useProfitSeries(params: Record<string, unknown> = {}) {
  return useQuery({
    queryKey: ["profit", params],
    queryFn: () => getProfitSeries(params),
  });
}
