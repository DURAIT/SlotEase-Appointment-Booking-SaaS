import { Link } from "react-router-dom";
import { primaryClass, ghostClass } from "../components/ui";

const steps = [
  { n: "01", title: "Share one link", body: "Each business gets a page like /book/glow-salon. No app for the customer." },
  { n: "02", title: "They pick a free slot", body: "Times come from your hours, minus what's already booked, in the length of the service." },
  { n: "03", title: "The database keeps the promise", body: "Two people can tap the same time. One booking is saved. The other gets slot taken." },
];

export function Landing() {
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5">
        <span className="font-display text-2xl font-semibold">SlotEase</span>
        <nav className="flex items-center gap-2">
          <Link to="/login" className="rounded-full px-4 py-2 text-sm font-semibold text-ink">
            Log in
          </Link>
          <Link to="/signup" className={`${primaryClass} h-10 px-4 text-sm`}>
            Start free
          </Link>
        </nav>
      </header>

      <main className="mx-auto grid max-w-6xl items-center gap-10 px-4 pb-16 pt-6 md:grid-cols-[1.1fr_0.9fr] md:pt-10">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal">Clinics, salons, physio</p>
          <h1 className="mt-3 font-display text-4xl font-semibold leading-[1.05] text-ink sm:text-6xl">
            The booking page that cannot double-book.
          </h1>
          <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted">
            Phone calls and WhatsApp notes lose the slot when two people ask at once. SlotEase shows only free
            times, then refuses a second booking for the same one.
          </p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <Link to="/book/glow-salon" className={primaryClass}>
              Book Glow Salon
            </Link>
            <Link to="/login" className={ghostClass}>
              Owner dashboard
            </Link>
          </div>
          <p className="mt-4 text-sm text-muted">Demo login is on the sign-in page. Your own page takes a minute to create.</p>
        </div>

        <div className="mx-auto w-full max-w-sm rounded-[2rem] border border-line bg-white p-4 shadow-card">
          <div className="rounded-[1.4rem] bg-teal-dark px-5 py-6 text-white">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal-soft">Today</p>
            <p className="mt-2 font-display text-3xl">Glow Salon</p>
            <p className="mt-2 text-sm text-stone-200">12 bookings · 1 no-show · Est. ₹5,800</p>
          </div>
          <ul className="mt-3 space-y-2">
            {[
              ["10:00 AM", "Priya S", "Haircut", "Completed"],
              ["10:45 AM", "Amit K", "Beard", "Booked"],
              ["11:15 AM", "Neha R", "Haircut", "Booked"],
            ].map(([time, name, service, status]) => (
              <li key={time} className="flex items-center justify-between rounded-2xl border border-line px-3 py-3">
                <div>
                  <p className="text-sm font-semibold">{time}</p>
                  <p className="text-sm text-muted">
                    {name} · {service}
                  </p>
                </div>
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${status === "Completed" ? "bg-emerald-100 text-emerald-800" : "bg-teal-soft text-teal-dark"}`}>
                  {status}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </main>

      <section className="border-t border-line bg-white">
        <div className="mx-auto grid max-w-6xl gap-6 px-4 py-14 md:grid-cols-3">
          {steps.map((step) => (
            <article key={step.n}>
              <p className="font-display text-3xl text-coral">{step.n}</p>
              <h2 className="mt-2 text-xl font-semibold">{step.title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted">{step.body}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
