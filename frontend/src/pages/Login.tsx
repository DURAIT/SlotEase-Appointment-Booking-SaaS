import { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { ApiError } from "../api";
import { useAuth } from "../auth";
import { Banner, fieldClass, primaryClass } from "../components/ui";

export function Login() {
  const { token, ready, login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (ready && token) {
    return <Navigate to="/dashboard" replace />;
  }

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign in.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4 py-10">
      <Link to="/" className="font-display text-2xl font-semibold">
        SlotEase
      </Link>
      <h1 className="mt-6 font-display text-4xl font-semibold">Welcome back</h1>
      <p className="mt-2 text-sm text-muted">This is the owner side. Customers never need an account.</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        {error && <Banner tone="error">{error}</Banner>}
        <label className="block text-sm font-semibold" htmlFor="email">
          Email
          <input
            id="email"
            className={fieldClass}
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>
        <label className="block text-sm font-semibold" htmlFor="password">
          Password
          <input
            id="password"
            className={fieldClass}
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
        <button className={`${primaryClass} w-full`} type="submit" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
      <button
        type="button"
        className="mt-4 text-left text-sm font-semibold text-teal"
        onClick={() => {
          setEmail("owner@glowsalon.example");
          setPassword("GlowSalon123");
        }}
      >
        Use the Glow Salon demo
      </button>
      <p className="mt-6 text-sm text-muted">
        New business?{" "}
        <Link to="/signup" className="font-semibold text-teal">
          Create a booking page
        </Link>
      </p>
    </div>
  );
}
