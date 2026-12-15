import { useEffect, useState } from "react";
import { ApiError, api } from "../api";
import { useAuth } from "../auth";
import { Banner, Spinner, fieldClass, primaryClass } from "../components/ui";
import { rupees } from "../format";
import type { Service } from "../types";

type Draft = { name: string; duration_min: string; price: string };

const emptyDraft: Draft = { name: "", duration_min: "45", price: "500" };

export function Services() {
  const { token } = useAuth();
  const [services, setServices] = useState<Service[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [editing, setEditing] = useState<number | null>(null);
  const [edit, setEdit] = useState<Draft>(emptyDraft);
  const [confirmDelete, setConfirmDelete] = useState<number | null>(null);

  async function load() {
    if (!token) return;
    const rows = await api<Service[]>("/services", {}, token);
    setServices(rows);
  }

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    load()
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Could not load services.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  async function create(event: React.FormEvent) {
    event.preventDefault();
    if (!token) return;
    setError(null);
    try {
      await api(
        "/services",
        {
          method: "POST",
          body: JSON.stringify({
            name: draft.name,
            duration_min: Number(draft.duration_min),
            price: Number(draft.price),
          }),
        },
        token,
      );
      setDraft(emptyDraft);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add that service.");
    }
  }

  async function save(id: number) {
    if (!token) return;
    setError(null);
    try {
      await api(
        `/services/${id}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            name: edit.name,
            duration_min: Number(edit.duration_min),
            price: Number(edit.price),
          }),
        },
        token,
      );
      setEditing(null);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save that service.");
    }
  }

  async function remove(id: number) {
    if (!token) return;
    setError(null);
    try {
      await api(`/services/${id}`, { method: "DELETE" }, token);
      setConfirmDelete(null);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete that service.");
    }
  }

  return (
    <div>
      <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal">Menu</p>
      <h1 className="mt-1 font-display text-4xl font-semibold">Services</h1>
      <p className="mt-2 max-w-xl text-sm text-muted">Duration decides how the free slots are cut. Price is what the dashboard counts toward estimated revenue.</p>

      <form onSubmit={create} className="mt-5 grid gap-3 rounded-3xl border border-line bg-white p-4 sm:grid-cols-[1.4fr_0.7fr_0.7fr_auto] sm:items-end">
        <label className="text-sm font-semibold">
          Name
          <input className={fieldClass} required value={draft.name} onChange={(event) => setDraft({ ...draft, name: event.target.value })} />
        </label>
        <label className="text-sm font-semibold">
          Minutes
          <input className={fieldClass} required type="number" min={5} max={480} value={draft.duration_min} onChange={(event) => setDraft({ ...draft, duration_min: event.target.value })} />
        </label>
        <label className="text-sm font-semibold">
          Price (₹)
          <input className={fieldClass} required type="number" min={0} value={draft.price} onChange={(event) => setDraft({ ...draft, price: event.target.value })} />
        </label>
        <button className={primaryClass} type="submit">
          Add
        </button>
      </form>

      {error && (
        <div className="mt-4">
          <Banner tone="error">{error}</Banner>
        </div>
      )}
      {loading ? (
        <Spinner label="Loading services" />
      ) : (
        <ul className="mt-4 space-y-3">
          {services.map((service) => (
            <li key={service.id} className="rounded-3xl border border-line bg-white p-4">
              {editing === service.id ? (
                <div className="grid gap-3 sm:grid-cols-3">
                  <input className={fieldClass} value={edit.name} onChange={(event) => setEdit({ ...edit, name: event.target.value })} />
                  <input className={fieldClass} type="number" min={5} value={edit.duration_min} onChange={(event) => setEdit({ ...edit, duration_min: event.target.value })} />
                  <input className={fieldClass} type="number" min={0} value={edit.price} onChange={(event) => setEdit({ ...edit, price: event.target.value })} />
                  <div className="flex gap-2 sm:col-span-3">
                    <button type="button" className={primaryClass} onClick={() => void save(service.id)}>
                      Save
                    </button>
                    <button type="button" className="h-12 px-4 text-sm font-semibold text-muted" onClick={() => setEditing(null)}>
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-lg font-semibold">{service.name}</p>
                    <p className="text-sm text-muted">
                      {service.duration_min} min · {rupees(service.price)}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      className="h-11 rounded-full border border-line px-4 text-sm font-semibold"
                      onClick={() => {
                        setEditing(service.id);
                        setEdit({
                          name: service.name,
                          duration_min: String(service.duration_min),
                          price: String(service.price),
                        });
                      }}
                    >
                      Edit
                    </button>
                    {confirmDelete === service.id ? (
                      <button type="button" className="h-11 rounded-full bg-coral px-4 text-sm font-semibold text-white" onClick={() => void remove(service.id)}>
                        Confirm delete
                      </button>
                    ) : (
                      <button type="button" className="h-11 px-3 text-sm font-semibold text-muted" onClick={() => setConfirmDelete(service.id)}>
                        Delete
                      </button>
                    )}
                  </div>
                </div>
              )}
            </li>
          ))}
          {services.length === 0 && <li className="text-sm text-muted">No services yet. Add the first one above.</li>}
        </ul>
      )}
    </div>
  );
}
