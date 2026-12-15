import { useEffect, useState } from "react";
import { ApiError, api } from "../api";
import { useAuth } from "../auth";
import { Banner, Spinner, fieldClass, primaryClass } from "../components/ui";
import { DAY_NAMES } from "../format";
import type { WorkingHour } from "../types";

type Row = { open: boolean; open_time: string; close_time: string };

function blankWeek(): Row[] {
  return DAY_NAMES.map((_, index) => ({
    open: index < 6,
    open_time: "10:00",
    close_time: "19:00",
  }));
}

export function Hours() {
  const { token } = useAuth();
  const [rows, setRows] = useState<Row[]>(blankWeek);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    api<{ hours: WorkingHour[] }>("/working-hours", {}, token)
      .then((data) => {
        if (cancelled) return;
        if (data.hours.length === 0) return;
        const next = blankWeek().map((row) => ({ ...row, open: false }));
        for (const hour of data.hours) {
          next[hour.weekday] = {
            open: true,
            open_time: hour.open_time.slice(0, 5),
            close_time: hour.close_time.slice(0, 5),
          };
        }
        setRows(next);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Could not load hours.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  function update(index: number, patch: Partial<Row>) {
    setSaved(false);
    setRows((current) => current.map((row, rowIndex) => (rowIndex === index ? { ...row, ...patch } : row)));
  }

  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (!token) return;
    setSaving(true);
    setError(null);
    setSaved(false);
    const hours = rows.flatMap((row, weekday) =>
      row.open ? [{ weekday, open_time: row.open_time, close_time: row.close_time }] : [],
    );
    try {
      await api("/working-hours", { method: "PUT", body: JSON.stringify({ hours }) }, token);
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save hours.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <Spinner label="Loading working hours" />;
  }

  return (
    <div>
      <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal">Schedule</p>
      <h1 className="mt-1 font-display text-4xl font-semibold">Working hours</h1>
      <p className="mt-2 max-w-xl text-sm text-muted">Closed days offer no slots. Times are in Asia/Kolkata, which is the business clock for this install.</p>
      <form onSubmit={save} className="mt-5 space-y-3">
        {error && <Banner tone="error">{error}</Banner>}
        {saved && <Banner tone="info">Hours saved. The booking page uses them immediately.</Banner>}
        {rows.map((row, index) => (
          <div key={DAY_NAMES[index]} className="grid grid-cols-1 items-center gap-3 rounded-3xl border border-line bg-white p-4 sm:grid-cols-[9rem_auto_1fr_1fr]">
            <p className="font-semibold">{DAY_NAMES[index]}</p>
            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={row.open} onChange={(event) => update(index, { open: event.target.checked })} />
              Open
            </label>
            <label className="text-sm font-semibold">
              From
              <input className={fieldClass} type="time" disabled={!row.open} value={row.open_time} onChange={(event) => update(index, { open_time: event.target.value })} />
            </label>
            <label className="text-sm font-semibold">
              Until
              <input className={fieldClass} type="time" disabled={!row.open} value={row.close_time} onChange={(event) => update(index, { close_time: event.target.value })} />
            </label>
          </div>
        ))}
        <button className={primaryClass} type="submit" disabled={saving}>
          {saving ? "Saving…" : "Save hours"}
        </button>
      </form>
    </div>
  );
}
