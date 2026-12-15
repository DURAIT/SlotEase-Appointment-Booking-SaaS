import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import { Shell } from "./components/Shell";
import { Book } from "./pages/Book";
import { Hours } from "./pages/Hours";
import { Landing } from "./pages/Landing";
import { Login } from "./pages/Login";
import { Services } from "./pages/Services";
import { Signup } from "./pages/Signup";
import { Today } from "./pages/Today";
import { Week } from "./pages/Week";

function RequireAuth() {
  const { token, ready } = useAuth();
  if (!ready) {
    return <p className="py-16 text-center text-sm text-muted">Loading your dashboard…</p>;
  }
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return <Outlet />;
}

function NotFound() {
  return (
    <div className="mx-auto max-w-md px-4 py-20 text-center">
      <h1 className="font-display text-4xl">That page isn't here</h1>
      <a href="/" className="mt-4 inline-block font-semibold text-teal">
        Go home
      </a>
    </div>
  );
}

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/book/:slug" element={<Book />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route element={<RequireAuth />}>
        <Route element={<Shell />}>
          <Route path="/dashboard" element={<Today />} />
          <Route path="/dashboard/week" element={<Week />} />
          <Route path="/dashboard/services" element={<Services />} />
          <Route path="/dashboard/hours" element={<Hours />} />
        </Route>
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
