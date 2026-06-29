import { login } from "@/lib/auth";
import { useConfig } from "@/lib/useConfig";
import { Radio } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

export function LoginPage() {
  const nav = useNavigate();
  const { brand } = useConfig();
  const [email, setEmail] = useState("demo@fieldmind.local");
  const [password, setPassword] = useState("demo");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await login(email, password);
      nav(r === "technician" ? "/t" : "/queue");
    } catch {
      setError("Invalid credentials. Try demo@fieldmind.local / demo.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex h-screen items-center justify-center bg-slate-900">
      <form onSubmit={submit} className="w-80 rounded-2xl bg-white p-8 shadow-xl">
        <div className="mb-6 flex items-center gap-2">
          <Radio className="h-7 w-7 text-brand" />
          <div>
            <div className="text-lg font-bold text-slate-800">{brand.name}</div>
            <div className="text-xs text-slate-400">{brand.tagline} — dispatcher sign-in</div>
          </div>
        </div>
        <label className="mb-1 block text-xs font-medium text-slate-500">Email</label>
        <input
          name="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="mb-3 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand focus:outline-none"
        />
        <label className="mb-1 block text-xs font-medium text-slate-500">Password</label>
        <input
          name="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="mb-4 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand focus:outline-none"
        />
        {error && <div className="mb-3 text-xs text-rose-600">{error}</div>}
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-lg bg-brand py-2 text-sm font-semibold text-white hover:bg-brand-dark disabled:opacity-50"
        >
          {busy ? "Signing in…" : "Sign in"}
        </button>
        <p className="mt-4 text-center text-[11px] text-slate-400">demo@fieldmind.local · demo</p>
      </form>
    </div>
  );
}
