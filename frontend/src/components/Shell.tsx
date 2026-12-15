import { NavLink, Outlet, Link } from "react-router-dom";
import { useAuth } from "../auth";

const links = [
  { to: "/dashboard", label: "Today", end: true },
  { to: "/dashboard/week", label: "Week", end: false },
  { to: "/dashboard/services", label: "Services", end: false },
  { to: "/dashboard/hours", label: "Hours", end: false },
];

function itemClass(active: boolean, onDark: boolean): string {
  if (onDark) {
    return `rounded-2xl px-3 py-2.5 text-sm font-semibold ${active ? "bg-white text-teal-dark" : "text-stone-200 hover:bg-white/10"}`;
  }
  return `flex flex-1 flex-col items-center gap-0.5 py-2 text-xs font-semibold ${active ? "text-teal" : "text-muted"}`;
}

export function Shell() {
  const { business, logout } = useAuth();

  return (
    <div className="min-h-screen md:grid md:grid-cols-[240px_1fr]">
      <aside className="hidden bg-teal-dark text-white md:flex md:min-h-screen md:flex-col md:px-4 md:py-6">
        <Link to="/dashboard" className="px-3 font-display text-2xl font-semibold tracking-tight">
          SlotEase
        </Link>
        <p className="mt-1 px-3 text-sm text-stone-300">{business?.name}</p>
        <nav className="mt-8 flex flex-col gap-1">
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end} className={({ isActive }) => itemClass(isActive, true)}>
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto flex flex-col gap-2 px-1">
          {business && (
            <Link to={`/book/${business.slug}`} className="rounded-2xl px-3 py-2 text-sm font-semibold text-stone-200 hover:bg-white/10">
              Booking page
            </Link>
          )}
          <button type="button" onClick={logout} className="rounded-2xl px-3 py-2 text-left text-sm font-semibold text-stone-300 hover:bg-white/10">
            Log out
          </button>
        </div>
      </aside>

      <div className="min-w-0 pb-28 md:pb-0">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-line bg-paper/95 px-4 py-3 backdrop-blur md:hidden">
          <div>
            <p className="font-display text-lg font-semibold leading-none">SlotEase</p>
            <p className="mt-1 text-xs text-muted">{business?.name}</p>
          </div>
          <button type="button" onClick={logout} className="text-sm font-semibold text-teal">
            Log out
          </button>
        </header>
        <main className="mx-auto w-full max-w-5xl px-4 py-5 md:px-8 md:py-8">
          <Outlet />
        </main>
        <nav className="fixed inset-x-0 bottom-0 z-20 grid grid-cols-4 border-t border-line bg-white md:hidden">
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end} className={({ isActive }) => itemClass(isActive, false)}>
              {link.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  );
}
