import { Check, FileCheck2, Landmark, Tags } from "lucide-react";
import { ButtonLink } from "@/components/ui/button";

const features = [
  {
    icon: Landmark,
    title: "Bank connection",
    body: "Connect the party account through Open Banking. Transactions arrive read-only, and nobody re-keys a statement again.",
  },
  {
    icon: Tags,
    title: "Auto-categorisation",
    body: "Spending is mapped to Electoral Commission categories and donations are flagged for permissibility checks. You can override any of it.",
  },
  {
    icon: FileCheck2,
    title: "Pre-filled returns",
    body: "Reportable donations are aggregated across the year for you. You check the pre-filled return, then submit it on PEF Online.",
  },
];

const included = [
  "Unlimited transactions",
  "Quarterly donation reports",
  "Permissibility check list",
  "PDF return summaries",
  "Email support from a real person",
];

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <span className="text-lg font-semibold tracking-tight">ECReady</span>
        <ButtonLink href="/login" variant="ghost">
          Sign in
        </ButtonLink>
      </header>

      <main className="flex-1">
        <section className="mx-auto max-w-4xl px-4 pb-20 pt-16 text-center sm:px-6 sm:pt-24">
          <p className="mb-4 text-sm font-medium uppercase tracking-wider text-slate-500">
            For UK party treasurers
          </p>
          <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-6xl">
            EC compliance in 10 minutes. Not 10 hours.
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg text-pretty text-slate-600">
            Connect your party bank account. Pre-fill your EC return in 2 minutes. You review it, then submit it on
            PEF Online.
          </p>
          <div className="mt-10 flex justify-center gap-3">
            <ButtonLink href="/login" className="px-6 py-3 text-base">
              Start your free trial
            </ButtonLink>
          </div>
        </section>

        <section className="border-y border-slate-200 bg-white">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 md:grid-cols-3">
            {features.map(({ icon: Icon, title, body }) => (
              <div key={title}>
                <Icon className="size-6 text-slate-900" aria-hidden />
                <h2 className="mt-4 text-lg font-semibold">{title}</h2>
                <p className="mt-2 text-slate-600">{body}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
          <div className="mx-auto max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
            <h2 className="text-lg font-semibold">Per party</h2>
            <p className="mt-4 flex items-baseline gap-1">
              <span className="text-5xl font-semibold tracking-tight">£99</span>
              <span className="text-slate-600">/month</span>
            </p>
            <ul className="mt-6 space-y-3 text-slate-700">
              {included.map((item) => (
                <li key={item} className="flex gap-3">
                  <Check className="mt-0.5 size-5 shrink-0 text-emerald-600" aria-hidden />
                  {item}
                </li>
              ))}
            </ul>
            <ButtonLink href="/login" className="mt-8 w-full py-3">
              Start your free trial
            </ButtonLink>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 py-8 text-center text-sm text-slate-500">
        ECReady is not affiliated with the Electoral Commission. Treasurers remain responsible for their returns.
      </footer>
    </div>
  );
}
