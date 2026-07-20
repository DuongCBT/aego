import React, { useState } from "react";
import { Loader2, Shield } from "lucide-react";
import { useAuth } from "../auth/AuthContext";

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#09090b] flex items-center justify-center text-zinc-100 font-sans px-4">
      <div className="w-full max-w-sm">
        <div className="flex flex-col items-center mb-8">
          <div className="w-12 h-12 bg-blue-600 rounded-lg flex items-center justify-center shadow-lg mb-4">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <span className="text-[10px] font-semibold font-mono text-[#71717a] uppercase tracking-widest">
            SENTINEL
          </span>
          <span className="text-sm font-bold text-white tracking-tight mt-1">AI DLP GOVERNANCE</span>
        </div>

        <form
          onSubmit={handleSubmit}
          className="bg-[#111114] border border-[#27272a] rounded-xl p-6 flex flex-col gap-4 shadow-2xl"
        >
          <div>
            <label className="block text-[10px] font-mono uppercase tracking-wider text-[#71717a] mb-1.5">
              Email
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-[#0c0c0e] border border-[#27272a] focus:border-blue-500 rounded-lg py-2.5 px-3 text-sm text-white focus:outline-none"
              placeholder="you@company.com"
              autoComplete="username"
            />
          </div>
          <div>
            <label className="block text-[10px] font-mono uppercase tracking-wider text-[#71717a] mb-1.5">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-[#0c0c0e] border border-[#27272a] focus:border-blue-500 rounded-lg py-2.5 px-3 text-sm text-white focus:outline-none"
              placeholder="••••••••"
              autoComplete="current-password"
            />
          </div>

          {error && (
            <div className="text-xs text-red-400 bg-red-950/30 border border-red-900/40 rounded-lg px-3 py-2">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="mt-2 w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-60 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-lg py-2.5 flex items-center justify-center gap-2 transition cursor-pointer"
          >
            {isSubmitting && <Loader2 className="w-4 h-4 animate-spin" />}
            Sign In
          </button>
        </form>
      </div>
    </div>
  );
}
