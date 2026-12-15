import { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { ApiError } from "../api";
import { useAuth } from "../auth";
import { Banner, fieldClass, primaryClass } from "../components/ui";
import { slugify } from "../format";

export function Signup() {
  const { token, ready, register } = useAuth();
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [slugTouched, setSlugTouched] = useState(false);
  const [phone, setPhone] = useState("");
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
      await register({
        business_name: name,
        slug,
        phone,
        email,
        password,
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the account.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4 py-10">
      <Link to="/" className="font-display text-2xl font-semibold">
        SlotEase
      </Link>
      <h1 className="mt-6 font-display text-4xl font-semibold">Open your page</h1>
      <p className="mt-2 text-sm text-muted">One business, one owner. You can add services and hours next.</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        {error && <Banner tone="error">{error}</Banner>}
        <label className="block text-sm font-semibold" htmlFor="business-name">
          Business name
          <input
            id="business-name"
            className={fieldClass}
            required
            minLength={2}
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              if (!slugTouched) {
                setSlug(slugify(event.target.value));
              }
            }}
          />
        </label>
        <label className="block text-sm font-semibold" htmlFor="slug">
          Booking link
          <input
            id="slug"
            className={fieldClass}
            required
            pattern="[a-z0-9]+(?:-[a-z0-9]+)*"
            value={slug}
            onChange={(event) => {
              setSlugTouched(true);
              setSlug(slugify(event.target.value));
            }}
          />
        </label>
        <p className="-mt-2 text-xs text-muted">Customers will use /book/{slug || "your-name"}</p>
        <label className="block text-sm font-semibold" htmlFor="phone">
          WhatsApp phone
          <input
            id="phone"
            className={fieldClass}
            required
            inputMode="tel"
            autoComplete="tel"
            placeholder="+91 98xxx xxxxx"
            value={phone}
            onChange={(event) => setPhone(event.target.value)}
          />
        </label>
        <label className="block text-sm font-semibold" htmlFor="email">
          Email
          <input
            id="email"
            className={fieldClass}
            type="email"
            autoComplete="email"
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
            autoComplete="new-password"
            required
            minLength={8}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
        <button className={`${primaryClass} w-full`} type="submit" disabled={busy}>
          {busy ? "Creating…" : "Create booking page"}
        </button>
      </form>
      <p className="mt-6 text-sm text-muted">
        Already open?{" "}
        <Link to="/login" className="font-semibold text-teal">
          Sign in
        </Link>
      </p>
    </div>
  );
}
