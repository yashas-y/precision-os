"use client";

import { Button, Input } from "@/components/ui";
import { api, setToken } from "@/lib/api";
import { Sparkles } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("demo@precision-os.dev");
  const [password, setPassword] = useState("demo1234");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const { access_token } = await api<{ access_token: string }>("/auth/login", {
        method: "POST",
        body: { email, password },
      });
      setToken(access_token);
      router.push("/patients");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
      setBusy(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <Sparkles className="mx-auto h-9 w-9 text-accent" />
          <h1 className="mt-3 text-2xl font-bold tracking-tight">
            Precision<span className="text-accent">OS</span>
          </h1>
          <p className="mt-1 text-sm text-ink-muted">The AI operating system for personalized medicine</p>
        </div>

        <form onSubmit={submit} className="space-y-3 rounded-2xl border border-edge bg-surface p-6">
          <Input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <Input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          {error && <p className="text-sm text-critical">{error}</p>}
          <Button type="submit" disabled={busy} className="w-full">
            {busy ? "Signing in…" : "Sign in"}
          </Button>
          <p className="pt-1 text-center text-xs text-ink-muted">
            No account?{" "}
            <Link href="/register" className="font-semibold text-accent hover:underline">
              Create one
            </Link>
          </p>
        </form>

        <p className="mt-4 text-center text-xs text-ink-muted">
          Demo account is pre-filled — just press <span className="font-semibold text-ink-secondary">Sign in</span>.
        </p>
      </div>
    </main>
  );
}
