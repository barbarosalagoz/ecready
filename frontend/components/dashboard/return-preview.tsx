"use client";

import { Download } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, Notice } from "@/components/ui/card";
import { api, apiBlob, type ReturnDetail, type ReturnSummary } from "@/lib/api";
import { date, money } from "@/lib/format";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="px-5 py-5">
      <h3 className="mb-3 font-semibold text-slate-900">{title}</h3>
      {children}
    </div>
  );
}

function Table({ head, rows }: { head: string[]; rows: React.ReactNode[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[560px] text-sm">
        <thead className="text-left text-slate-600">
          <tr>
            {head.map((h, i) => (
              <th key={h} className={`border-b border-slate-200 py-2 pr-3 font-medium ${i === head.length - 1 ? "text-right" : ""}`}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((cells, r) => (
            <tr key={r}>
              {cells.map((c, i) => (
                <td key={i} className={`py-2 pr-3 align-top ${i === cells.length - 1 ? "text-right tabular-nums" : ""}`}>
                  {c}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ReturnPreview({ ret, onFiled }: { ret: ReturnDetail; onFiled: (r: ReturnSummary) => void }) {
  const p = ret.preview;
  const [submissionRef, setSubmissionRef] = useState("");
  const [busy, setBusy] = useState<"pdf" | "file" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function downloadPdf() {
    setBusy("pdf");
    setError(null);
    try {
      const blob = await apiBlob(`/returns/${ret.id}/pdf`);
      const url = URL.createObjectURL(blob);
      const a = Object.assign(document.createElement("a"), {
        href: url,
        download: `ec-return-${p.period_start}-to-${p.period_end}.pdf`,
      });
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy(null);
  }

  async function markFiled() {
    setBusy("file");
    setError(null);
    try {
      onFiled(
        await api<ReturnSummary>(`/returns/${ret.id}/filed`, {
          method: "POST",
          body: JSON.stringify({ ec_submission_ref: submissionRef || null }),
        }),
      );
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy(null);
  }

  return (
    <Card>
      <CardHeader
        title={`Donation report: ${date(p.period_start)} to ${date(p.period_end)}`}
        description={
          <>
            Due by <strong>{date(p.due_date)}</strong>.{" "}
            {ret.status === "filed"
              ? `Marked as filed${ret.ec_submission_ref ? ` (ref ${ret.ec_submission_ref})` : ""}.`
              : "Draft. Updates when you change categories."}
          </>
        }
        action={
          <Button variant="secondary" onClick={downloadPdf} disabled={busy !== null}>
            <Download className="size-4" aria-hidden />
            {busy === "pdf" ? "Preparing…" : "Download PDF"}
          </Button>
        }
      />

      <div className="space-y-3 px-5 pt-5">
        {error && <Notice tone="error">{error}</Notice>}
        {p.needs_review > 0 && (
          <Notice tone="warn">
            {p.needs_review === 1
              ? "1 transaction in this period still needs a category. Review it before you file."
              : `${p.needs_review} transactions in this period still need a category. Review them before you file.`}
          </Notice>
        )}
      </div>

      <div className="divide-y divide-slate-200">
        <Section title="1. Reportable donations">
          {p.is_nil_return ? (
            <Notice>
              No donations reach the reporting threshold this quarter. Submit a nil report in PEF Online, unless your
              last four quarterly reports were all nil reports (you&apos;re then exempt until something is reportable).
            </Notice>
          ) : (
            <Table
              head={["Received", "Donor", "Why it's reportable", "Amount"]}
              rows={p.reportable_donations.map((d) => [
                date(d.date),
                d.donor ?? <span className="text-red-700">Unidentified</span>,
                <span key="r" className="text-slate-600">{d.reason}</span>,
                money(d.amount),
              ])}
            />
          )}
          <p className="mt-3 text-xs text-slate-500">
            Threshold: more than {money(p.initial_threshold)} from one source in a calendar year, then each further{" "}
            {money(p.subsequent_threshold)}. Only donations over £500 count.
          </p>
        </Section>

        <Section title="2. Donations over £500 to check">
          {p.permissibility_checks.length === 0 ? (
            <p className="text-sm text-slate-500">None in this period.</p>
          ) : (
            <Table
              head={["Received", "Donor", "What to do", "Amount"]}
              rows={p.permissibility_checks.map((c) => [
                date(c.date),
                c.donor ?? <span className="text-red-700">Unidentified</span>,
                <span key="i" className="text-slate-600">{c.issue}</span>,
                money(c.amount),
              ])}
            />
          )}
        </Section>

        <Section title="3. Spending by EC category">
          <Table
            head={["Category", "Campaign spending", "Items", "Amount"]}
            rows={[
              ...p.spending.map((s) => [
                s.category ? s.label : <span className="text-amber-800">Needs review</span>,
                s.is_campaign ? "Yes" : "No",
                s.count,
                money(s.amount),
              ]),
              [<strong key="t">Total</strong>, "", "", <strong key="a">{money(p.totals.expenditure)}</strong>],
            ]}
          />
        </Section>

        <Section title="4. Income">
          <Table
            head={["Type", "Amount"]}
            rows={[
              ["Donations (all sizes)", money(p.totals.donations)],
              ["Membership fees", money(p.totals.membership_fees)],
              ["Other income", money(p.totals.other_income)],
            ]}
          />
        </Section>

        {ret.status === "draft" && (
          <div className="flex flex-wrap items-end gap-3 bg-slate-50 px-5 py-5">
            <label className="block">
              <span className="text-sm font-medium text-slate-700">PEF Online reference (optional)</span>
              <input
                value={submissionRef}
                onChange={(e) => setSubmissionRef(e.target.value)}
                className="mt-1 block rounded-md border border-slate-300 bg-white px-3 py-2 focus:border-slate-900 focus:outline-none"
              />
            </label>
            <Button onClick={markFiled} disabled={busy !== null}>
              {busy === "file" ? "Saving…" : "I've filed this in PEF Online"}
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}
