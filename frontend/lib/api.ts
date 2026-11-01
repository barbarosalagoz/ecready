import { getSupabase } from "./supabase-client";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function authHeader(): Promise<Record<string, string>> {
  const supabase = getSupabase();
  if (!supabase) return { Authorization: "Bearer demo" };
  const { data } = await supabase.auth.getSession();
  const token = data.session?.access_token;
  if (!token) throw new ApiError(401, "Not signed in");
  return { Authorization: `Bearer ${token}` };
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(await authHeader()), ...init.headers },
    });
  } catch (e) {
    if (e instanceof ApiError) throw e;
    throw new ApiError(0, "Can't reach the ECReady server. Check your connection and try again.");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `Request failed (${res.status})`;
    throw new ApiError(res.status, detail);
  }
  return res;
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  return (await request(path, init)).json();
}

export async function apiBlob(path: string): Promise<Blob> {
  return (await request(path)).blob();
}

// Decimals arrive as strings from the API.
export type Money = string;

export interface Party {
  id: string;
  name: string;
  ec_ref: string | null;
  is_accounting_unit: boolean;
}

export interface Me {
  user_id: string;
  email: string | null;
  party: Party | null;
}

export interface BankStatus {
  mode: "truelayer" | "demo";
  connected: boolean;
  last_synced_at: string | null;
  transaction_count: number;
}

export interface Category {
  key: string;
  label: string;
  group: "income" | "campaign" | "other";
}

export interface Transaction {
  id: string;
  amount: Money;
  currency: string;
  description: string | null;
  counterparty: string | null;
  date: string;
  ec_category: string | null;
  category_source: "rule" | "manual" | null;
  is_categorised: boolean;
}

export interface ReturnSummary {
  id: string;
  return_type: string;
  period_start: string;
  period_end: string;
  status: "draft" | "filed";
  total_donations: Money | null;
  total_expenditure: Money | null;
  filed_at: string | null;
  ec_submission_ref: string | null;
  created_at: string;
}

export interface ReturnPreview {
  party_name: string;
  ec_ref: string | null;
  period_start: string;
  period_end: string;
  due_date: string;
  is_nil_return: boolean;
  reportable_donations: { transaction_id: string; donor: string | null; date: string; amount: Money; reason: string }[];
  permissibility_checks: { transaction_id: string; donor: string | null; date: string; amount: Money; issue: string }[];
  spending: { category: string | null; label: string; is_campaign: boolean; amount: Money; count: number }[];
  totals: {
    donations: Money;
    membership_fees: Money;
    other_income: Money;
    expenditure: Money;
    campaign_expenditure: Money;
  };
  needs_review: number;
  initial_threshold: Money;
  subsequent_threshold: Money;
}

export interface ReturnDetail extends ReturnSummary {
  preview: ReturnPreview;
}
