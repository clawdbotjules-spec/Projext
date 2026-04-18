import { useQuery } from "@tanstack/react-query";
import { listInventory } from "../api/client";

export function useInventory(params: Record<string, unknown> = {}) {
  return useQuery({
    queryKey: ["inventory", params],
    queryFn: () => listInventory(params),
  });
}
