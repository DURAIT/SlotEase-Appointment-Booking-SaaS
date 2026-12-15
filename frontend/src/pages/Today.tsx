import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, api } from "../api";
import { useAuth } from "../auth";
import { Banner, Spinner, StatusPill } from "../components/ui";
import { longDate, percent, rupees, timeLabel, todayISO } from "../format";
import type { Appointment, AppointmentStatus, Stats } from "../types";

export function Today() {
  const { token, business, timezone } = useAuth();
  const [rows, setRows] = useState<Appointment[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pendingId, setPendingId] = useState<number | null>(null);
  const day = todayISO(timezone);

  const load = useCallback(async () => {
    if (!token) return;
    setError(null);
    const [appointments, summary] = await Promise.all([
      api<Appointment[]>(`/appointments?date=${day}`, {}, token),
      api<Stats>(`/stats?from=${day}&to=${day}`, {}, token),
    ]);
    setRows(appointments);
    setStats(summary);
  }, [token, day]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    load()
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Could not load today.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [load]);

  async function mark(id: number, status: AppointmentStatus) {
    if (!token) return;
    setPendingId(id);
    setError(null);
    try {
      await api(`/appointments/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }, token);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update that appointment.");
    } finally {
      setPendingId(null);
    }
  }

  return (
    <div>
      <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal">{business?.name}</p>
      <h1 className="mt-1 font-display text-4xl font-semibold">{longDate(day, timezone)}</h1>
      {stats && (
        <div className="mt-5 grid grid-cols-3 gap-2 sm:gap-3">
          <Stat label="Bookings" value={String(stats.bookings)} />
          <Stat label="No-shows" value={`${stats.no_shows} · ${percent(stats.no_show_rate)}`} />
          <Stat label="Estimated" value={rupees(stats.estimated_revenue)} />
        </div>
      )}
      {error && (
        <div className="mt-4">
          <Banner tone="error">{error}</Banner>
        </div>
      )}
      {loading ? (
        <Spinner label="Loading today's book" />
      ) : rows.length === 0 ? (
        <div className="mt-6 rounded-3xl border border-dashed border-line bg-white p-6">
          <h2 className="font-display text-2xl">Nothing booked today</h2>
          <p className="mt-2 text-sm leading-relaxed text-muted">
            Add a service and set your hours, then share your page
            {business ? ` /book/${business.slug}` : ""}.
          </p>
          <div className="mt-4 flex flex-wrap gap-3 text-sm font-semibold">
            <Link className="text-teal" to="/dashboard/services">
              Services
            </Link>
            <Link className="text-teal" to="/dashboard/hours">
              Working hours
            </Link>
            {business && (
              <Link className="text-teal" to={`/book/${business.slug}`}>
                Open booking page
              </Link>
            )}
          </div>
        </div>
      ) : (
        <ul className="mt-5 space-y-3">
          {rows.map((row) => (
            <li key={row.id} className="rounded-3xl border border-line bg-white p-4 shadow-sm">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm font-semibold text-teal">{timeLabel(row.start_time, timezone)}</p>
                  <p className="mt-1 text-lg font-semibold">{row.customer_name}</p>
                  <p className="text-sm text-muted">
                    {row.service_name} · {row.duration_min} min · {rupees(row.price)} · {row.customer_phone}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusPill status={row.status} />
                  {row.status === "booked" && (
                    <>
                      <button
                        type="button"
                        disabled={pendingId === row.id}
                        onClick={() => void mark(row.id, "completed")}
                        className="h-11 rounded-full bg-teal px-4 text-sm font-semibold text-white disabled:opacity-50"
                      >
                        Completed
                      </button>
                      <button
                        type="button"
                        disabled={pendingId === row.id}
                        onClick={() => void mark(row.id, "no_show")}
                        className="h-11 rounded-full border border-line px-4 text-sm font-semibold disabled:opacity-50"
                      >
                        No-show
                      </button>
                      <button
                        type="button"
                        disabled={pendingId === row.id}
                        onClick={() => void mark(row.id, "cancelled")}
                        className="h-11 px-2 text-sm font-semibold text-muted disabled:opacity-50"
                      >
                        Cancel
                      </button>
                    </>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-line bg-white px-3 py-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p>
      <p className="mt-1 text-lg font-semibold leading-tight sm:text-2xl">{value}</p>
    </div>
  );
}
