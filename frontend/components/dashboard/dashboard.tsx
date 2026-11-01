"use client";

import { FileText, ListChecks, LogOut } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { BankCard } from "@/components/dashboard/bank-card";
import { OnboardingForm } from "@/components/dashboard/onboarding-form";
import { ReturnPreview } from "@/components/dashboard/return-preview";
import { TransactionList } from "@/components/dashboard/transaction-list";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, Notice } from "@/components/ui/card";
import {
  api,
  ApiError,
  type BankStatus,
  type Category,
  type Me,
  type ReturnDetail,
  type ReturnSummary,
  type Transaction,
} from "@/lib/api";
import { date, money, recentQuarters } from "@/lib/format";
import { DEMO_MODE, getSupabase } from "@/lib/supabase-client";

type Tab = "transactions" | "returns";

const BANK_ERRORS: Record<string, string> = {
  cancelled: "Bank connection was cancelled. You can try again whenever you're ready.",
  invalid_state: "That bank connection link expired. Please start again.",
  exchange_failed: "Your bank didn't confirm the connection. Please try again.",
  sync_failed: "Your bank is connected, but we couldn't fetch transactions yet. Try Sync now in a few minutes.",
};

function bannerFrom(params: URLSearchParams): { tone: "ok" | "error"; text: string } | null {
  if (params.get("connected")) return { tone: "ok", text: "Bank account connected. Your transactions are below." };
  const bankError = params.get("bank_error");
  if (bankError) return { tone: "error", text: BANK_ERRORS[bankError] ?? "Bank connection failed. Please try again." };
  return null;
}

export function Dashboard() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [me, setMe] = useState<Me | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("transactions");
  const [banner] = useState(() => bannerFrom(searchParams));

  const [status, setStatus] = useState<BankStatus | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [returns, setReturns] = useState<ReturnSummary[]>([]);
  const [current, setCurrent] = useState<ReturnDetail | null>(null);

  // Rendered in the browser under Suspense, so today's date is the visitor's, not the build's.
  const [quarters] = useState(() => recentQuarters());
  const [quarter, setQuarter] = useState(quarters[1].start); // last completed quarter
  const [generating, setGenerating] = useState(false);
  const [returnError, setReturnError] = useState<string | null>(null);

  const loadPartyData = useCallback(async () => {
    const [s, t, c, r] = await Promise.all([
      api<BankStatus>("/banks/status"),
      api<Transaction[]>("/transactions"),
      api<Category[]>("/transactions/categories"),
      api<ReturnSummary[]>("/returns"),
    ]);
    setStatus(s);
    setTransactions(t);
    setCategories(c);
    setReturns(r);
  }, []);

  useEffect(() => {
    if (window.location.search) window.history.replaceState(null, "", "/dashboard");

    (async () => {
      try {
        const m = await api<Me>("/auth/me");
        setMe(m);
        if (m.party) await loadPartyData();
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) router.replace("/login");
        else setLoadError((e as Error).message);
      }
    })();
  }, [loadPartyData, router]);

  async function refreshCurrentReturn() {
    if (!current) return;
    try {
      setCurrent(await api<ReturnDetail>(`/returns/${current.id}`));
    } catch {
      // The preview will refresh next time it's opened.
    }
  }

  async function generate() {
    const q = quarters.find((x) => x.start === quarter)!;
    setGenerating(true);
    setReturnError(null);
    try {
      const detail = await api<ReturnDetail>("/returns", {
        method: "POST",
        body: JSON.stringify({ period_start: q.start, period_end: q.end }),
      });
      setCurrent(detail);
      setReturns(await api<ReturnSummary[]>("/returns"));
    } catch (e) {
      setReturnError((e as Error).message);
    }
    setGenerating(false);
  }

  async function open(id: string) {
    setReturnError(null);
    try {
      setCurrent(await api<ReturnDetail>(`/returns/${id}`));
    } catch (e) {
      setReturnError((e as Error).message);
    }
  }

  async function signOut() {
    await getSupabase()?.auth.signOut();
    router.replace("/");
  }

  if (loadError) {
    return (
      <main className="mx-auto w-full max-w-lg px-4 py-20">
        <Notice tone="error">{loadError}</Notice>
        <Button variant="secondary" className="mt-4" onClick={() => window.location.reload()}>
          Try again
        </Button>
      </main>
    );
  }

  if (!me || (me.party && !status)) {
    return (
      <main className="flex flex-1 items-center justify-center text-slate-500" aria-busy>
        Loading your dashboard…
      </main>
    );
  }

  if (!me.party) {
    return (
      <main className="px-4 py-16">
        <OnboardingForm
          onCreated={async (party) => {
            setMe({ ...me, party });
            await loadPartyData();
          }}
        />
      </main>
    );
  }

  const reviewCount = transactions.filter((t) => !t.ec_category).length;
  const nav: [Tab, string, typeof ListChecks, number?][] = [
    ["transactions", "Transactions", ListChecks, reviewCount],
    ["returns", "Returns", FileText],
  ];

  return (
    <div className="flex flex-1 flex-col md:flex-row">
      <aside className="border-b border-slate-200 bg-white md:w-60 md:shrink-0 md:border-b-0 md:border-r">
        <div className="flex items-center justify-between px-5 py-4 md:block">
          <Link href="/" className="text-lg font-semibold tracking-tight">
            ECReady
          </Link>
          <p className="truncate text-sm text-slate-600 md:mt-1">{me.party.name}</p>
        </div>
        <nav className="flex gap-1 px-3 pb-3 md:flex-col">
          {nav.map(([key, label, Icon, badge]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              aria-current={tab === key ? "page" : undefined}
              className={`flex items-center gap-3 rounded-md px-3 py-2 text-sm ${
                tab === key ? "bg-slate-100 font-medium text-slate-900" : "text-slate-600 hover:bg-slate-50"
              }`}
            >
              <Icon className="size-4" aria-hidden />
              {label}
              {!!badge && (
                <span className="ml-auto rounded-full bg-amber-100 px-2 text-xs font-medium text-amber-900">{badge}</span>
              )}
            </button>
          ))}
          {!DEMO_MODE && (
            <button onClick={signOut} className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 md:mt-4">
              <LogOut className="size-4" aria-hidden />
              Sign out
            </button>
          )}
        </nav>
      </aside>

      <main className="min-w-0 flex-1 space-y-6 px-4 py-6 sm:px-8">
        {DEMO_MODE && <Notice>Demo mode: made-up data, nothing is sent to a bank or the Electoral Commission.</Notice>}
        {banner && <Notice tone={banner.tone}>{banner.text}</Notice>}

        {tab === "transactions" ? (
          <>
            <BankCard status={status!} onChanged={loadPartyData} />
            <TransactionList
              transactions={transactions}
              categories={categories}
              onUpdated={(t) => {
                setTransactions((all) => all.map((x) => (x.id === t.id ? t : x)));
                refreshCurrentReturn();
              }}
            />
          </>
        ) : (
          <>
            <Card>
              <CardHeader
                title="Quarterly donation report"
                description="Builds the report from your categorised transactions, ready to copy into PEF Online."
              />
              <div className="flex flex-wrap items-end gap-3 px-5 py-5">
                <label className="block">
                  <span className="text-sm font-medium text-slate-700">Quarter</span>
                  <select
                    value={quarter}
                    onChange={(e) => setQuarter(e.target.value)}
                    className="mt-1 block rounded-md border border-slate-300 bg-white px-3 py-2"
                  >
                    {quarters.map((q) => (
                      <option key={q.start} value={q.start}>
                        {q.label}
                      </option>
                    ))}
                  </select>
                </label>
                <Button onClick={generate} disabled={generating || transactions.length === 0}>
                  {generating ? "Generating…" : "Generate return"}
                </Button>
                {transactions.length === 0 && (
                  <p className="text-sm text-slate-500">Connect your bank account first.</p>
                )}
              </div>
              {returnError && (
                <div className="px-5 pb-5">
                  <Notice tone="error">{returnError}</Notice>
                </div>
              )}
              {returns.length > 0 && (
                <ul className="divide-y divide-slate-100 border-t border-slate-200 text-sm">
                  {returns.map((r) => (
                    <li key={r.id}>
                      <button
                        onClick={() => open(r.id)}
                        className={`flex w-full flex-wrap items-center gap-x-4 gap-y-1 px-5 py-3 text-left hover:bg-slate-50 ${
                          current?.id === r.id ? "bg-slate-50" : ""
                        }`}
                      >
                        <span className="font-medium text-slate-900">
                          {date(r.period_start)} to {date(r.period_end)}
                        </span>
                        <span
                          className={`rounded-full px-2 text-xs font-medium ${
                            r.status === "filed" ? "bg-emerald-100 text-emerald-900" : "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {r.status === "filed" ? "Filed" : "Draft"}
                        </span>
                        <span className="text-slate-600 sm:ml-auto">
                          Donations {money(r.total_donations ?? 0)} · Spending {money(r.total_expenditure ?? 0)}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            {current && (
              <ReturnPreview
                key={current.id}
                ret={current}
                onFiled={(r) => {
                  setReturns((all) => all.map((x) => (x.id === r.id ? r : x)));
                  setCurrent({ ...current, ...r });
                }}
              />
            )}
          </>
        )}
      </main>
    </div>
  );
}
