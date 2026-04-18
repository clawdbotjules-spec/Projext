import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const api = axios.create({ baseURL, timeout: 30_000 });

export interface Product {
  id: string;
  upc?: string;
  asin?: string;
  title: string;
  brand?: string;
  category?: string;
  image_url?: string;
  is_amazon_gated: boolean;
}

export interface Deal {
  id: string;
  retailer: string;
  retailer_url: string;
  original_price: number;
  clearance_price: number;
  discount_pct: number;
  in_stock: boolean;
  found_at: string;
  status: string;
  product: Product;
}

export interface InventoryItem {
  id: string;
  product_id: string;
  quantity: number;
  purchase_price: number;
  purchase_date: string;
  status: string;
  current_platform?: string | null;
  purchase_retailer?: string | null;
  notes?: string | null;
  condition: string;
  created_at: string;
  updated_at: string;
  product: Product;
}

export interface Listing {
  id: string;
  inventory_id: string;
  platform: string;
  platform_listing_id?: string | null;
  listing_url?: string | null;
  list_price: number;
  listed_at: string;
  sell_by_date?: string | null;
  auto_escalate: boolean;
  status: string;
  views: number;
  watchers: number;
  price_drops: number;
  sold_at?: string | null;
  sold_price?: number | null;
  net_profit?: number | null;
}

export interface SummaryMetrics {
  total_inventory_value: number;
  total_expected_revenue: number;
  items_listed: number;
  items_sold_week: number;
  items_sold_month: number;
  profit_week: number;
  profit_month: number;
  average_roi: number;
  sell_through_ebay: number;
  sell_through_marketplace: number;
  sell_through_fba: number;
}

export interface ProfitPoint {
  date: string;
  profit: number;
  revenue: number;
  cost: number;
}

export interface FBAShipment {
  id: string;
  shipment_name?: string | null;
  status: string;
  items?: unknown;
  total_units?: number | null;
  estimated_profit?: number | null;
  shipping_cost?: number | null;
  tracking_number?: string | null;
  created_at: string;
}

export const listDeals = (params: Record<string, unknown> = {}) =>
  api.get<Deal[]>("/api/deals", { params }).then((r) => r.data);

export const purchaseDeal = (id: string, body: Record<string, unknown>) =>
  api.post<InventoryItem>(`/api/deals/${id}/purchase`, body).then((r) => r.data);

export const skipDeal = (id: string) =>
  api.post(`/api/deals/${id}/skip`).then((r) => r.data);

export const scanRetailer = (retailer: string) =>
  api.post(`/api/deals/scan`, null, { params: { retailer } }).then((r) => r.data);

export const listInventory = (params: Record<string, unknown> = {}) =>
  api.get<InventoryItem[]>("/api/inventory", { params }).then((r) => r.data);

export const listOnEbay = (id: string, body: Record<string, unknown> = {}) =>
  api.post<Listing>(`/api/inventory/${id}/list-ebay`, body).then((r) => r.data);

export const logMarketplace = (id: string, body: Record<string, unknown>) =>
  api.post<Listing>(`/api/inventory/${id}/log-marketplace`, body).then((r) => r.data);

export const escalateInventory = (id: string) =>
  api.post(`/api/inventory/${id}/escalate`).then((r) => r.data);

export const listListings = (params: Record<string, unknown> = {}) =>
  api.get<Listing[]>("/api/listings", { params }).then((r) => r.data);

export const updateListingPrice = (id: string, listPrice: number) =>
  api.put<Listing>(`/api/listings/${id}/price`, { list_price: listPrice }).then((r) => r.data);

export const endListing = (id: string) =>
  api.post(`/api/listings/${id}/end`).then((r) => r.data);

export const getSummary = () =>
  api.get<SummaryMetrics>("/api/analytics/summary").then((r) => r.data);

export const getProfitSeries = (params: Record<string, unknown> = {}) =>
  api.get<ProfitPoint[]>("/api/analytics/profit", { params }).then((r) => r.data);

export const getPlatformMetrics = () =>
  api.get("/api/analytics/platform").then((r) => r.data);

export const getCategoryMetrics = () =>
  api.get("/api/analytics/categories").then((r) => r.data);

export const getROIDistribution = () =>
  api.get("/api/analytics/roi").then((r) => r.data);

export const getSettings = () => api.get("/api/settings").then((r) => r.data);
export const updateSetting = (key: string, value: unknown) =>
  api.put(`/api/settings/${key}`, value).then((r) => r.data);

export const listFbaShipments = () =>
  api.get<FBAShipment[]>("/api/fba/shipments").then((r) => r.data);

export const createFbaShipment = (inventoryIds: string[], name?: string) =>
  api
    .post<FBAShipment>("/api/fba/shipments", {
      shipment_name: name,
      inventory_ids: inventoryIds,
    })
    .then((r) => r.data);

export const getPrepChecklist = (shipmentId: string) =>
  api.get(`/api/fba/shipments/${shipmentId}/checklist`).then((r) => r.data);
