export type AppointmentStatus = "booked" | "completed" | "cancelled" | "no_show";

export type Business = {
  id: number;
  name: string;
  slug: string;
  phone: string;
  plan: string;
};

export type User = {
  id: number;
  email: string;
  role: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: User;
  business: Business;
  timezone: string;
};

export type PublicBusiness = {
  name: string;
  slug: string;
  phone: string;
  timezone: string;
};

export type Service = {
  id: number;
  name: string;
  duration_min: number;
  price: number;
};

export type WorkingHour = {
  weekday: number;
  open_time: string;
  close_time: string;
};

export type Slot = {
  start: string;
  label: string;
};

export type SlotsResponse = {
  date: string;
  service_id: number;
  slots: Slot[];
};

export type Appointment = {
  id: number;
  service_id: number;
  service_name: string;
  duration_min: number;
  price: number;
  customer_name: string;
  customer_phone: string;
  start_time: string;
  end_time: string;
  status: AppointmentStatus;
};

export type BookResponse = {
  booking_id: number;
  message: string;
  whatsapp_url: string;
  payment_url: string | null;
  appointment: Appointment;
};

export type Stats = {
  from: string;
  to: string;
  bookings: number;
  booked: number;
  completed: number;
  no_shows: number;
  cancelled: number;
  no_show_rate: number;
  estimated_revenue: number;
};

export type WeekResponse = {
  start: string;
  days: { date: string; appointments: Appointment[] }[];
};

export type RegisterInput = {
  business_name: string;
  slug: string;
  phone: string;
  email: string;
  password: string;
};
