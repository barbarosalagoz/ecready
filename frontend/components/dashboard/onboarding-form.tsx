"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, Notice } from "@/components/ui/card";
import { api, type Party } from "@/lib/api";

const input =
  "mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-slate-900 focus:border-slate-900 focus:outline-none";

export function OnboardingForm({ onCreated }: { onCreated: (party: Party) => void }) {
  const [form, setForm] = useState({ name: "", ec_ref: "", full_name: "", is_accounting_unit: false });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      onCreated(await api<Party>("/auth/party", { method: "POST", body: JSON.stringify(form) }));
    } catch (err) {
      setError((err as Error).message);
      setSaving(false);
    }
  }

  return (
    <Card className="mx-auto max-w-lg">
      <CardHeader title="Set up your party" description="This goes on the return summaries you generate." />
      <form onSubmit={submit} className="space-y-4 px-5 py-5">
        {error && <Notice tone="error">{error}</Notice>}
        <label className="block">
          <span className="text-sm font-medium text-slate-700">Party or accounting unit name</span>
          <input required className={input} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </label>
        <label className="block">
          <span className="text-sm font-medium text-slate-700">EC registration number (optional)</span>
          <input
            className={input}
            placeholder="e.g. PP1234"
            value={form.ec_ref}
            onChange={(e) => setForm({ ...form, ec_ref: e.target.value })}
          />
        </label>
        <label className="block">
          <span className="text-sm font-medium text-slate-700">Your name</span>
          <input className={input} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        </label>
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            className="mt-1 size-4"
            checked={form.is_accounting_unit}
            onChange={(e) => setForm({ ...form, is_accounting_unit: e.target.checked })}
          />
          <span className="text-sm text-slate-700">
            This is an accounting unit (a local branch registered with the EC), not the central party. Accounting
            units have a lower donation reporting threshold.
          </span>
        </label>
        <Button type="submit" disabled={saving} className="w-full py-3">
          {saving ? "Saving…" : "Continue"}
        </Button>
      </form>
    </Card>
  );
}
