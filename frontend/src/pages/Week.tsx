import { useEffect, useState } from "react";
import { ApiError, api } from "../api";
import { useAuth } from "../auth";
import { Banner, Spinner, StatusPill } from "../components/ui";
import { addDays, mondayOf, shortDate, timeLabel, todayISO } from "../format";
import type { WeekResponse } from "../types";

export function Week() {
  const { token, timezone } = useAuth();
  const [start, setStart] = useState(() => mondayOf(todayISO(timezone)));
  const [week, setWeek] = useState<WeekResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const today = todayISO(timezone);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    api<WeekResponse>(`/appointments/week?start=${start}`, {}, token)
      .then((data) => {
        if (!cancelled) setWeek(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Could not load the week.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [token, start]);

  const end = addDays(start, 6);

  return (
    <div>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal">Week</p>
          <h1 className="mt-1 font-display text-4xl font-semibold">
            {shortDate(start, timezone)} – {shortDate(end, timezone)}
          </h1>
        </div>
        <div className="flex gap-2">
          <button type="button" className="h-11 rounded-full border border-line bg-white px-4 text-sm font-semibold" onClick={() => setStart(addDays(start, -7))}>
            Previous
          </button>
          <button type="button" className="h-11 rounded-full border border-line bg-white px-4 text-sm font-semibold" onClick={() => setStart(mondayOf(today))}>
            This week
          </button>
          <button type="button" className="h-11 rounded-full border border-line bg-white px-4 text-sm font-semibold" onClick={() => setStart(addDays(start, 7))}>
            Next
          </button>
        </div>
      </div>
      {error && (
        <div className="mt-4">
          <Banner tone="error">{error}</Banner>
        </div>
      )}
      {loading || !week ? (
        <Spinner label="Loading the week" />
      ) : (
        <div className="mt-5 grid grid-cols-1 gap-3 md:grid-cols-7">
          {week.days.map((day) => {
            const isToday = day.date === today;
            return (
              <section
                key={day.date}
                className={`rounded-3xl border bg-white p-3 ${isToday ? "border-teal" : "border-line"}`}
              >
                <h2 className="text-sm font-semibold">{shortDate(day.date, timezone)}</h2>
                {day.appointments.length === 0 ? (
                  <p className="mt-3 text-sm text-muted">Free</p>
                ) : (
                  <ul className="mt-3 space-y-2">
                    {day.appointments.map((row) => (
                      <li key={row.id} className="rounded-2xl bg-paper px-2.5 py-2">
                        <p className="text-xs font-semibold">{timeLabel(row.start_time, timezone)}</p>
                        <p className="text-sm font-semibold leading-tight">{row.customer_name}</p>
                        <p className="text-xs text-muted">{row.service_name}</p>
                        <div className="mt-1">
                          <StatusPill status={row.status} />
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
