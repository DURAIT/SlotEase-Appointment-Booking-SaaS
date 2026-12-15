import type { AppointmentStatus } from "../types";
import { statusLabel } from "../format";

export function Banner({ tone, children }: { tone: "error" | "info"; children: React.ReactNode }) {
  const styles =
    tone === "error" ? "border-coral/30 bg-red-50 text-coral-dark" : "border-teal/20 bg-teal-soft text-teal-dark";
  return <p className={`rounded-2xl border px-4 py-3 text-sm ${styles}`}>{children}</p>;
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <p className="py-10 text-center text-sm text-muted" role="status">
      {label}…
    </p>
  );
}

const pillStyles: Record<AppointmentStatus, string> = {
  booked: "bg-teal-soft text-teal-dark",
  completed: "bg-emerald-100 text-emerald-800",
  no_show: "bg-amber-100 text-amber-900",
  cancelled: "bg-stone-200 text-stone-600",
};

export function StatusPill({ status }: { status: AppointmentStatus }) {
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${pillStyles[status]}`}>
      {statusLabel(status)}
    </span>
  );
}

export const fieldClass =
  "mt-1 h-12 w-full rounded-2xl border border-line bg-white px-4 text-base text-ink shadow-sm outline-none placeholder:text-stone-400";

export const primaryClass =
  "inline-flex h-12 items-center justify-center rounded-full bg-coral px-5 text-base font-semibold text-white transition hover:bg-coral-dark disabled:cursor-not-allowed disabled:opacity-50";

export const ghostClass =
  "inline-flex h-12 items-center justify-center rounded-full border border-line bg-white px-5 text-base font-semibold text-ink transition hover:border-teal/40";
