import { useQuery } from "@tanstack/react-query";
import { listDeals } from "../api/client";

export function useDeals(params: Record<string, unknown> = {}) {
  return useQuery({
    queryKey: ["deals", params],
    queryFn: () => listDeals(params),
  });
}
