"use client";

import { useState } from "react";
import { Card, CardHeader, Notice } from "@/components/ui/card";
import { api, type Category, type Transaction } from "@/lib/api";
import { date, money } from "@/lib/format";

const GROUPS: [Category["group"], string][] = [
  ["income", "Money in"],
  ["campaign", "Campaign spending"],
  ["other", "Other"],
];

export function TransactionList({
  transactions,
  categories,
  onUpdated,
}: {
  transactions: Transaction[];
  categories: Category[];
  onUpdated: (t: Transaction) => void;
}) {
  const [onlyReview, setOnlyReview] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const reviewCount = transactions.filter((t) => !t.ec_category).length;
  const shown = onlyReview ? transactions.filter((t) => !t.ec_category) : transactions;

  async function update(t: Transaction, patch: Partial<Pick<Transaction, "ec_category" | "counterparty">>) {
    setError(null);
    try {
      onUpdated(await api<Transaction>(`/transactions/${t.id}`, { method: "PATCH", body: JSON.stringify(patch) }));
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <Card>
      <CardHeader
        title="Transactions"
        description="Check each category. Your changes are saved straight away and used in every return."
        action={
          <div className="flex rounded-md border border-slate-300 p-0.5 text-sm" role="group" aria-label="Filter">
            {[
              [false, `All (${transactions.length})`],
              [true, `Needs review (${reviewCount})`],
            ].map(([value, label]) => (
              <button
                key={String(value)}
                onClick={() => setOnlyReview(value as boolean)}
                aria-pressed={onlyReview === value}
                className={`rounded px-3 py-1 ${onlyReview === value ? "bg-slate-900 text-white" : "text-slate-600 hover:text-slate-900"}`}
              >
                {label}
              </button>
            ))}
          </div>
        }
      />
      {error && (
        <div className="px-5 pt-4">
          <Notice tone="error">{error}</Notice>
        </div>
      )}
      {shown.length === 0 ? (
        <p className="px-5 py-10 text-center text-slate-500">
          {onlyReview ? "Nothing needs review. Every transaction has a category." : "No transactions yet. Connect your bank account to bring them in."}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-sm">
            <thead className="bg-slate-50 text-left text-slate-600">
              <tr>
                <th className="px-5 py-2 font-medium">Date</th>
                <th className="px-3 py-2 font-medium">Description</th>
                <th className="px-3 py-2 font-medium">Payer / payee</th>
                <th className="px-3 py-2 text-right font-medium">Amount</th>
                <th className="px-5 py-2 font-medium">EC category</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {shown.map((t) => {
                const amount = Number(t.amount);
                return (
                  <tr key={t.id} className={t.ec_category ? "" : "bg-amber-50/60"}>
                    <td className="whitespace-nowrap px-5 py-2 text-slate-600">{date(t.date)}</td>
                    <td className="px-3 py-2 text-slate-900">{t.description}</td>
                    <td className="px-3 py-2">
                      <input
                        key={t.counterparty ?? ""}
                        defaultValue={t.counterparty ?? ""}
                        placeholder={amount > 0 ? "Who gave this?" : ""}
                        aria-label="Payer or payee"
                        onBlur={(e) => {
                          if ((e.target.value.trim() || null) !== t.counterparty) update(t, { counterparty: e.target.value });
                        }}
                        className="w-full min-w-36 rounded border border-transparent px-2 py-1 hover:border-slate-300 focus:border-slate-900 focus:outline-none"
                      />
                    </td>
                    <td className={`whitespace-nowrap px-3 py-2 text-right tabular-nums ${amount > 0 ? "text-emerald-700" : "text-slate-900"}`}>
                      {amount > 0 ? "+" : ""}
                      {money(amount)}
                    </td>
                    <td className="px-5 py-2">
                      <div className="flex items-center gap-2">
                        <select
                          value={t.ec_category ?? ""}
                          aria-label="EC category"
                          onChange={(e) => update(t, { ec_category: e.target.value || null })}
                          className={`rounded-md border px-2 py-1 ${t.ec_category ? "border-slate-300" : "border-amber-400 bg-white"}`}
                        >
                          <option value="">Choose a category…</option>
                          {GROUPS.map(([group, label]) => (
                            <optgroup key={group} label={label}>
                              {categories.filter((c) => c.group === group).map((c) => (
                                <option key={c.key} value={c.key}>
                                  {c.label}
                                </option>
                              ))}
                            </optgroup>
                          ))}
                        </select>
                        {t.category_source === "rule" && <span className="text-xs text-slate-500">Auto</span>}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
