"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { Button, ButtonLink } from "@/components/ui/button";
import { Notice } from "@/components/ui/card";
import { DEMO_MODE, getSupabase } from "@/lib/supabase-client";

export function LoginForm() {
  const searchParams = useSearchParams();
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent">("idle");
  const [error, setError] = useState<string | null>(() =>
    searchParams.get("error") === "link"
      ? "That sign-in link has expired or was already used. Send yourself a new one."
      : null,
  );

  async function sendLink(e: React.FormEvent) {
    e.preventDefault();
    const supabase = getSupabase();
    if (!supabase) return;
    setState("sending");
    setError(null);
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: `${window.location.origin}/api/auth/callback` },
    });
    if (error) {
      setError(error.message);
      setState("idle");
    } else {
      setState("sent");
    }
  }

  return (
    <main className="flex flex-1 items-center justify-center px-4 py-16">
      <div className="w-full max-w-sm">
        <Link href="/" className="text-lg font-semibold tracking-tight">
          ECReady
        </Link>
        <h1 className="mt-8 text-2xl font-semibold tracking-tight">Sign in or start your trial</h1>

        {DEMO_MODE ? (
          <div className="mt-6 space-y-4">
            <Notice>
              Supabase isn&apos;t configured yet, so sign-in is switched off. Demo mode uses a test treasurer account
              and made-up bank data.
            </Notice>
            <ButtonLink href="/dashboard" className="w-full py-3">
              Continue in demo mode
            </ButtonLink>
          </div>
        ) : state === "sent" ? (
          <div className="mt-6">
            <Notice tone="ok">
              Check <strong>{email}</strong> for a sign-in link. It expires in an hour.
            </Notice>
            <Button variant="ghost" className="mt-4" onClick={() => setState("idle")}>
              Use a different email
            </Button>
          </div>
        ) : (
          <form onSubmit={sendLink} className="mt-6 space-y-4">
            <p className="text-slate-600">We&apos;ll email you a link. You don&apos;t need a password.</p>
            {error && <Notice tone="error">{error}</Notice>}
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Email address</span>
              <input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-slate-900 focus:border-slate-900 focus:outline-none"
                placeholder="treasurer@yourparty.org.uk"
              />
            </label>
            <Button type="submit" className="w-full py-3" disabled={state === "sending"}>
              {state === "sending" ? "Sending…" : "Email me a sign-in link"}
            </Button>
          </form>
        )}
      </div>
    </main>
  );
}
