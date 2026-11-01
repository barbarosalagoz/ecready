"use client";

import { Landmark, RefreshCw } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, Notice } from "@/components/ui/card";
import { api, type BankStatus } from "@/lib/api";
import { date } from "@/lib/format";

export function BankCard({ status, onChanged }: { status: BankStatus; onChanged: () => void }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ tone: "ok" | "error"; text: string } | null>(null);

  async function run(path: "/banks/connect" | "/banks/sync") {
    setBusy(true);
    setMessage(null);
    try {
      const res = await api<{ redirect_url: string | null; imported: number }>(path, { method: "POST" });
      if (res.redirect_url) {
        window.location.href = res.redirect_url;
        return;
      }
      setMessage({ tone: "ok", text: res.imported ? `Imported ${res.imported} new transactions.` : "You're up to date." });
      onChanged();
    } catch (e) {
      setMessage({ tone: "error", text: (e as Error).message });
    }
    setBusy(false);
  }

  return (
    <Card className="p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="rounded-full bg-slate-100 p-3">
            <Landmark className="size-5 text-slate-700" aria-hidden />
          </div>
          <div>
            <p className="font-medium text-slate-900">
              {status.connected ? "Bank account connected" : "Connect your party bank account"}
            </p>
            <p className="text-sm text-slate-600">
              {status.connected
                ? `${status.transaction_count} transactions${status.last_synced_at ? `, last synced ${date(status.last_synced_at)}` : ""}.`
                : "Read-only access through Open Banking. We can't move money."}
              {status.mode === "demo" && " Demo mode uses made-up transactions."}
            </p>
          </div>
        </div>
        {status.connected ? (
          <Button variant="secondary" disabled={busy} onClick={() => run("/banks/sync")}>
            <RefreshCw className={`size-4 ${busy ? "animate-spin" : ""}`} aria-hidden />
            {busy ? "Syncing…" : "Sync now"}
          </Button>
        ) : (
          <Button disabled={busy} onClick={() => run("/banks/connect")}>
            {busy ? "Connecting…" : "Connect bank account"}
          </Button>
        )}
      </div>
      {message && (
        <div className="mt-4">
          <Notice tone={message.tone}>{message.text}</Notice>
        </div>
      )}
    </Card>
  );
}
