import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, api } from "../api";
import { Banner, Spinner, fieldClass, primaryClass } from "../components/ui";
import { addDays, dayNumber, rupees, todayISO, weekdayShort } from "../format";
import type { BookResponse, PublicBusiness, Service, SlotsResponse } from "../types";

export function Book() {
  const { slug = "" } = useParams();
  const [business, setBusiness] = useState<PublicBusiness | null>(null);
  const [services, setServices] = useState<Service[]>([]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState<string | null>(null);
  const [serviceId, setServiceId] = useState<number | null>(null);
  const [date, setDate] = useState<string | null>(null);
  const [slots, setSlots] = useState<SlotsResponse["slots"]>([]);
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [selectedStart, setSelectedStart] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<BookResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setPageError(null);
    Promise.all([
      api<PublicBusiness>(`/public/${slug}`),
      api<Service[]>(`/public/${slug}/services`),
    ])
      .then(([info, list]) => {
        if (cancelled) return;
        setBusiness(info);
        setServices(list);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setPageError(err instanceof ApiError ? err.message : "This booking page is unavailable.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [slug]);

  useEffect(() => {
    if (!business || serviceId === null) return;
    const zone = business.timezone;
    const service = serviceId;
    let cancelled = false;
    setSlotsLoading(true);
    setFormError(null);
    (async () => {
      try {
        const start = todayISO(zone);
        for (let offset = 0; offset < 14; offset += 1) {
          const candidate = addDays(start, offset);
          const data = await api<SlotsResponse>(
            `/public/${slug}/slots?service_id=${service}&date=${candidate}`,
          );
          if (cancelled) return;
          if (data.slots.length > 0 || offset === 13) {
            setDate(candidate);
            setSlots(data.slots);
            setSelectedStart(null);
            return;
          }
        }
      } catch (err) {
        if (!cancelled) {
          setFormError(err instanceof ApiError ? err.message : "Could not load times.");
        }
      } finally {
        if (!cancelled) setSlotsLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [business, serviceId, slug]);

  async function chooseDate(next: string) {
    if (!business || serviceId === null) return;
    setDate(next);
    setSelectedStart(null);
    setSlotsLoading(true);
    setFormError(null);
    try {
      const data = await api<SlotsResponse>(`/public/${slug}/slots?service_id=${serviceId}&date=${next}`);
      setSlots(data.slots);
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not load times.");
    } finally {
      setSlotsLoading(false);
    }
  }

  async function confirm(event: React.FormEvent) {
    event.preventDefault();
    if (serviceId === null || !selectedStart) return;
    setBusy(true);
    setFormError(null);
    try {
      const booked = await api<BookResponse>(`/public/${slug}/book`, {
        method: "POST",
        body: JSON.stringify({
          service_id: serviceId,
          start: selectedStart,
          customer_name: name,
          customer_phone: phone,
        }),
      });
      setResult(booked);
    } catch (err) {
      const message = err instanceof ApiError ? err.message : "Could not book that time.";
      setFormError(message);
      if (err instanceof ApiError && err.code === "SLOT_TAKEN" && date) {
        setSelectedStart(null);
        void chooseDate(date);
      }
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setResult(null);
    setName("");
    setPhone("");
    setSelectedStart(null);
    if (date) {
      void chooseDate(date);
    }
  }

  if (loading) {
    return <Spinner label="Opening the booking page" />;
  }
  if (pageError || !business) {
    return (
      <div className="mx-auto max-w-md px-4 py-16 text-center">
        <h1 className="font-display text-3xl">Page not found</h1>
        <p className="mt-3 text-muted">{pageError || "No business with that link."}</p>
        <Link to="/" className="mt-6 inline-block font-semibold text-teal">
          Back to SlotEase
        </Link>
      </div>
    );
  }

  const selectedService = services.find((service) => service.id === serviceId) ?? null;
  const selectedSlot = slots.find((slot) => slot.start === selectedStart) ?? null;
  const dates = business ? Array.from({ length: 14 }, (_, index) => addDays(todayISO(business.timezone), index)) : [];

  if (result) {
    return (
      <div className="mx-auto flex min-h-screen max-w-lg flex-col px-4 py-8">
        <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal">Booked</p>
        <h1 className="mt-2 font-display text-4xl font-semibold">{business.name}</h1>
        <div className="mt-6 rounded-3xl border border-line bg-white p-5 shadow-card">
          <p className="text-lg leading-relaxed">{result.message}</p>
          <p className="mt-3 text-sm text-muted">Reference #{result.booking_id}</p>
        </div>
        <a
          className="mt-5 inline-flex h-12 w-full items-center justify-center rounded-full bg-[#075E54] px-5 text-base font-semibold text-white"
          href={result.whatsapp_url}
          target="_blank"
          rel="noreferrer"
        >
          Message on WhatsApp
        </a>
        {result.payment_url && (
          <a className="mt-3 text-center text-sm font-semibold text-teal" href={result.payment_url}>
            Continue to payment
          </a>
        )}
        <button type="button" onClick={reset} className="mt-4 text-sm font-semibold text-muted">
          Book another time
        </button>
      </div>
    );
  }

  return (
    <div className="min-h-screen pb-28">
      <header className="bg-teal-dark px-4 pb-10 pt-6 text-white">
        <div className="mx-auto max-w-lg">
          <Link to="/" className="text-xs font-semibold uppercase tracking-[0.18em] text-teal-soft">
            SlotEase
          </Link>
          <h1 className="mt-2 font-display text-4xl font-semibold">{business.name}</h1>
          <p className="mt-2 text-sm text-stone-200">Choose a service, then a free time. We'll ask for your name and phone.</p>
        </div>
      </header>

      <div className="mx-auto -mt-6 max-w-lg space-y-4 px-4">
        {formError && <Banner tone="error">{formError}</Banner>}

        <section className="rounded-3xl border border-line bg-white p-4 shadow-card">
          <h2 className="text-sm font-semibold uppercase tracking-[0.14em] text-muted">Service</h2>
          {services.length === 0 ? (
            <p className="mt-3 text-sm text-muted">This business hasn't published any services yet.</p>
          ) : (
            <ul className="mt-3 space-y-2">
              {services.map((service) => {
                const active = service.id === serviceId;
                return (
                  <li key={service.id}>
                    <button
                      type="button"
                      aria-pressed={active}
                      onClick={() => setServiceId(service.id)}
                      className={`flex w-full items-center justify-between rounded-2xl border px-4 py-3 text-left ${active ? "border-teal bg-teal-soft" : "border-line bg-white"}`}
                    >
                      <span>
                        <span className="block font-semibold">{service.name}</span>
                        <span className="text-sm text-muted">{service.duration_min} min</span>
                      </span>
                      <span className="font-semibold">{rupees(service.price)}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        {selectedService && (
          <section className="rounded-3xl border border-line bg-white p-4 shadow-card">
            <h2 className="text-sm font-semibold uppercase tracking-[0.14em] text-muted">Date and time</h2>
            <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
              {dates.map((iso) => {
                const active = iso === date;
                return (
                  <button
                    key={iso}
                    type="button"
                    onClick={() => void chooseDate(iso)}
                    className={`min-w-[4.5rem] shrink-0 rounded-2xl border px-3 py-2 text-center ${active ? "border-teal bg-teal text-white" : "border-line bg-white"}`}
                  >
                    <span className="block text-xs font-semibold uppercase">{weekdayShort(iso, business.timezone)}</span>
                    <span className="block text-lg font-semibold">{dayNumber(iso)}</span>
                  </button>
                );
              })}
            </div>
            {slotsLoading ? (
              <Spinner label="Finding free times" />
            ) : slots.length === 0 ? (
              <p className="mt-4 text-sm text-muted">No free times this day. Try another date.</p>
            ) : (
              <div className="mt-4 grid grid-cols-3 gap-2">
                {slots.map((slot) => {
                  const active = slot.start === selectedStart;
                  return (
                    <button
                      key={slot.start}
                      type="button"
                      aria-pressed={active}
                      onClick={() => setSelectedStart(slot.start)}
                      className={`h-12 rounded-2xl border text-sm font-semibold ${active ? "border-coral bg-coral text-white" : "border-line bg-paper"}`}
                    >
                      {slot.label}
                    </button>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {selectedSlot && selectedService && (
          <form onSubmit={confirm} className="rounded-3xl border border-line bg-white p-4 shadow-card">
            <h2 className="text-sm font-semibold uppercase tracking-[0.14em] text-muted">Your details</h2>
            <p className="mt-2 text-sm text-ink">
              {selectedService.name} · {selectedSlot.label} · {rupees(selectedService.price)}
            </p>
            <label className="mt-4 block text-sm font-semibold" htmlFor="customer-name">
              Name
              <input
                id="customer-name"
                className={fieldClass}
                required
                minLength={2}
                autoComplete="name"
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
            <label className="mt-3 block text-sm font-semibold" htmlFor="customer-phone">
              Phone
              <input
                id="customer-phone"
                className={fieldClass}
                required
                inputMode="tel"
                autoComplete="tel"
                placeholder="98765 43210"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
              />
            </label>
            <button className={`${primaryClass} mt-4 w-full`} type="submit" disabled={busy}>
              {busy ? "Booking…" : "Confirm booking"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
