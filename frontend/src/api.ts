export type Report = {
  name: string;
  available: boolean;
  source: string | null;
  updated_at?: string;
  data: Record<string, unknown> | unknown[] | null;
  message?: string;
};

export type Business = {
  available: boolean;
  currency?: string;
  overview?: {
    transactions: number;
    invoices: number;
    customers: number;
    products: number;
    countries: number;
    gross_revenue: number;
    net_revenue: number;
    revenue_adjustments: number;
  };
  daily_sales?: {
    date: string;
    revenue: number;
  }[];
  country_performance?: {
    country: string;
    revenue: number;
  }[];
};

export type Overview = {
  application: string;
  version: string;
  data_mode: string;
  business: Business;
  lakehouse: Report;
  quality: Report;
  recovery: Report;
  cloud: Report;
  reports_available: number;
  reports_total: number;
};

export async function fetchAPI<T>(
  endpoint: string,
  signal?: AbortSignal
): Promise<T> {
  const response = await fetch(
    `/api/v1/${endpoint}`,
    { signal }
  );

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function record(value: unknown): Record<string, unknown> {
  return value !== null &&
    typeof value === "object" &&
    !Array.isArray(value)
    ? value as Record<string, unknown>
    : {};
}

export function numeric(
  value: unknown,
  ...keys: string[]
): number | undefined {
  let current = value;

  for (const key of keys) {
    current = record(current)[key];
  }

  return typeof current === "number" &&
    Number.isFinite(current)
    ? current
    : undefined;
}

export function formatNumber(value?: number): string {
  return value === undefined
    ? "Unavailable"
    : value.toLocaleString("en-GB");
}

export function formatMoney(value?: number): string {
  return value === undefined
    ? "Unavailable"
    : new Intl.NumberFormat("en-GB", {
        style: "currency",
        currency: "GBP",
        maximumFractionDigits: 2
      }).format(value);
}
