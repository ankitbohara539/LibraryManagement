import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Admin } from "./pages/Admin";
import { AuthPage } from "./pages/AuthPage";
import { BookDetail } from "./pages/BookDetail";
import { Catalog } from "./pages/Catalog";
import { Dashboard } from "./pages/Dashboard";
import { Profile } from "./pages/Profile";
import { About, Contact, Home } from "./pages/Public";
import { Recommendations } from "./pages/Recommendations";

function Guard({ session, role, children }) {
  if (!session?.token) return <Navigate to="/login" replace />;
  if (role && session.user?.role !== role) return <Navigate to="/catalog" replace />;
  return children;
}

export function App({ session, setSession }) {
  return (
    <Routes>
      <Route path="/" element={session?.token ? <Navigate to="/dashboard" replace /> : <Home />} />
      <Route path="/about" element={<About />} />
      <Route path="/contact" element={<Contact />} />
      <Route path="/login" element={<AuthPage mode="login" setSession={setSession} />} />
      <Route path="/register" element={<AuthPage mode="register" setSession={setSession} />} />
      <Route element={<Guard session={session}><Layout session={session} setSession={setSession} /></Guard>}>
        <Route path="/dashboard" element={<Dashboard session={session} />} />
        <Route path="/catalog" element={<Catalog session={session} />} />
        <Route path="/books/:id" element={<BookDetail session={session} />} />
        <Route path="/recommendations" element={<Recommendations session={session} kind="me" />} />
        <Route path="/popular" element={<Recommendations session={session} kind="popular" />} />
        <Route path="/profile" element={<Profile session={session} setSession={setSession} />} />
        <Route path="/admin" element={<Guard session={session} role="ADMIN"><Admin session={session} /></Guard>} />
      </Route>
    </Routes>
  );
}
